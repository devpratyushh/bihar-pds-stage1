"""Survey-weighted decomposition of Bihar household cereal quantity shares."""
from collections import Counter, defaultdict
from itertools import combinations
from math import log1p, sqrt

from pds import COARSE, DETAIL, RICE, WHEAT, records, write

BLOCKS = ('geography', 'demographics', 'income')
OUTCOMES = ('rice_share', 'wheat_share', 'coarse_share')


def bihar_records(level):
    stream = records(level)
    next(stream)
    for row in stream:
        if row[4] == '10':
            yield tuple(row[:16]), row


def load_sample(*, include_keys=False):
    households = {key: row for key, row in bihar_records(3)}
    heads = {key: row for key, row in bihar_records(2) if row[19] == '1'}
    sizes = defaultdict(dict)
    weights = {}
    for key, row in bihar_records(15):
        if row[19] in ('A2', 'B2', 'C2'):
            sizes[key][row[16]] = float(row[25])
            if row[17] == '3':
                weights[key] = int(row[-1])

    spending = defaultdict(Counter)
    for key, row in bihar_records(14):
        questionnaire, section, code, value = row[16], row[18], row[19], row[20]
        if questionnaire in ('C', 'D') and code != '539' and value:
            # Same recall conversion as mpce_section_benchmark.py.
            period = 365 / 30 if questionnaire == 'D' or code in {'409', '419', '899'} else 1
            if section.split('.')[0] in ('6', '7', '12'):
                period = 7 / 30
            spending[key][questionnaire] += float(value) / period

    cereals = defaultdict(Counter)
    for key, row in bihar_records(5):
        if row[18] in DETAIL and row[21]:
            cereals[key][row[18]] += float(row[21])

    sample, exclusions = [], Counter()
    for key, row in households.items():
        amounts = cereals[key]
        total = sum(amounts.values())
        if total <= 0:
            exclusions['no_positive_cereal_quantity'] += 1
            continue
        head = heads.get(key)
        visit_sizes = sizes[key]
        if (not head or not all(head[i] for i in (20, 21, 23))
                or not all(row[i] for i in (27, 28))
                or not all(visit_sizes.get(q, 0) > 0 for q in 'FCD')
                or weights.get(key, 0) <= 0):
            exclusions['missing_model_inputs'] += 1
            continue
        nonfood_mpce = sum(spending[key][q] / visit_sizes[q] for q in 'CD')
        groups = (
            ({'district': key[6], 'sector': key[3]}, {}),
            ({'head_gender': head[20], 'head_education': head[23],
              'religion': row[27], 'social_group': row[28]},
             {'household_size': visit_sizes['F'], 'head_age_decades': float(head[21]) / 10}),
            ({}, {'log1p_nonfood_mpce': log1p(nonfood_mpce)}),
        )
        shares = tuple(sum(amounts[code] for code in codes) / total
                       for codes in (RICE, WHEAT, COARSE))
        observation = (weights[key], groups, shares)
        sample.append((key, *observation) if include_keys else observation)
    assert len(sample) + sum(exclusions.values()) == len(households)
    print(f'Bihar households: {len(households)}; common sample: {len(sample)}; exclusions: {dict(exclusions)}')
    return sample


def fit(sample, selected):
    """Fit WLS using sparse design rows and the Cholesky factor of X'WX."""
    levels = defaultdict(set)
    continuous = set()
    for _, groups, _ in sample:
        for block in selected:
            categories, values = groups[block]
            for name, code in categories.items():
                levels[name].add(code)
            continuous.update(values)
    columns = sorted((name, code) for name, codes in levels.items() for code in sorted(codes)[1:])
    columns += [(name, '') for name in sorted(continuous)]
    index = {column: i for i, column in enumerate(columns, 1)}
    size = len(columns) + 1
    gram = [[0.0] * size for _ in range(size)]
    rhs = [[0.0] * size for _ in OUTCOMES]
    squares = [0.0] * len(OUTCOMES)
    for weight, groups, shares in sample:
        design = [(0, 1.0)]
        for block in selected:
            categories, values = groups[block]
            for item in categories.items():
                if item in index:
                    design.append((index[item], 1.0))
            design.extend((index[name, ''], value) for name, value in values.items())
        for i, value in design:
            weighted = weight * value
            for j, other in design:
                if j <= i:
                    gram[i][j] += weighted * other
            for k, share in enumerate(shares):
                rhs[k][i] += weighted * share
        for k, share in enumerate(shares):
            squares[k] += weight * share ** 2

    factor = [[0.0] * size for _ in range(size)]
    for i in range(size):
        for j in range(i + 1):
            value = gram[i][j] - sum(factor[i][k] * factor[j][k] for k in range(j))
            factor[i][j] = sqrt(value) if i == j else value / factor[j][j]

    result = []
    for cross, total in zip(rhs, squares):
        projected = []
        for i in range(size):
            projected.append((cross[i] - sum(factor[i][j] * projected[j] for j in range(i)))
                             / factor[i][i])
        intercept_ss = cross[0] ** 2 / gram[0][0]
        result.append((sum(value ** 2 for value in projected) - intercept_ss) / (total - intercept_ss))
    return result


def main():
    sample = load_sample()
    full = (0, 1, 2)
    models = {(): [0.0] * len(OUTCOMES)}
    for count in range(1, 4):
        for selected in combinations(full, count):
            models[selected] = fit(sample, selected)

    rows = []
    for k, outcome in enumerate(OUTCOMES):
        for selected, results in models.items():
            if selected:
                name = '+'.join(BLOCKS[i] for i in selected) if selected != full else 'combined'
                rows.append((outcome, 'model', name, len(sample), results[k]))
        for block, name in enumerate(BLOCKS):
            earlier = tuple(range(block))
            through = tuple(range(block + 1))
            others = tuple(i for i in full if i != block)
            sequential = models[through][k] - models[earlier][k]
            drop_one = models[full][k] - models[others][k]
            assert min(sequential, drop_one) >= -1e-10
            rows += [(outcome, 'sequential_delta_r2', name, len(sample), sequential),
                     (outcome, 'drop_one_delta_r2', name, len(sample), drop_one)]
    write('variance_decomposition.csv', ('outcome', 'statistic', 'model_or_block', 'households', 'value'), rows)


if __name__ == '__main__':
    main()
