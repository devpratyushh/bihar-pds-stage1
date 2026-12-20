"""Cross-validated Bihar cereal basket alignment, with a stratified PSU bootstrap."""

from collections import defaultdict
from random import Random
from statistics import mean, quantiles

from variance_decomposition import OUTCOMES, load_sample, write

FOLDS = 5
REPLICATES = 499
SEED = 202412
N_OUTCOMES = len(OUTCOMES)


def prepare(sample, rng):
    strata = defaultdict(set)
    psu_strata = {}
    households = defaultdict(list)
    for key, weight, _, shares in sample:
        psu = key[2]
        stratum = key[3], key[7], key[8]
        assert psu_strata.setdefault(psu, stratum) == stratum
        strata[stratum].add(psu)
        households[psu].append((key[6], weight, shares))

    by_fold = [[] for _ in range(FOLDS)]
    groups = []
    for stratum in sorted(strata):
        psus = sorted(strata[stratum])
        rng.shuffle(psus)
        groups.append(psus)
        start = rng.randrange(FOLDS)
        for index, psu in enumerate(psus):
            by_fold[(start + index) % FOLDS].append(psu)

    # Precompute weighted share totals by PSU and district for repeated fitting.
    totals = {}
    for psu, rows in households.items():
        cells = defaultdict(lambda: [0.0] * (N_OUTCOMES + 1))
        for district, weight, shares in rows:
            cell = cells[district]
            cell[0] += weight
            for k, share in enumerate(shares, 1):
                cell[k] += weight * share
        totals[psu] = cells
    return by_fold, groups, households, totals


def evaluate(by_fold, households, totals, factors):
    uniform_errors = [0.0] * N_OUTCOMES
    district_errors = [0.0] * N_OUTCOMES
    weight_sum = fallback_weight = 0.0
    fallback_count = 0
    for fold, test_psus in enumerate(by_fold):
        training = defaultdict(lambda: [0.0] * (N_OUTCOMES + 1))
        for index, psus in enumerate(by_fold):
            if index == fold:
                continue
            for psu in psus:
                factor = factors[psu]
                if factor == 0:
                    continue
                for district, cell in totals[psu].items():
                    for k, value in enumerate(cell):
                        training[district][k] += factor * value
        state = list(map(sum, zip(*training.values())))
        uniform = [value / state[0] for value in state[1:]]
        baskets = {district: [value / cell[0] for value in cell[1:]]
                   for district, cell in training.items()}
        for psu in test_psus:
            factor = factors[psu]
            if factor == 0:
                continue
            for district, weight, shares in households[psu]:
                weight *= factor
                basket = baskets.get(district, uniform)
                if district not in baskets:
                    fallback_count += 1
                    fallback_weight += weight
                weight_sum += weight
                for k, share in enumerate(shares):
                    uniform_errors[k] += weight * abs(share - uniform[k])
                    district_errors[k] += weight * abs(share - basket[k])

    uniform_mae = [100 * error / weight_sum for error in uniform_errors]
    district_mae = [100 * error / weight_sum for error in district_errors]
    uniform_mae.append(mean(uniform_mae))
    district_mae.append(mean(district_mae))
    metrics = [(u, d, 100 * (u - d) / u) for u, d in zip(uniform_mae, district_mae)]
    return metrics, fallback_count, 100 * fallback_weight / weight_sum


def bootstrap_factors(groups, rng):
    # Rao–Wu rescaling within sector × stratum × substratum, with fixed singletons.
    factors = dict.fromkeys((psu for group in groups for psu in group), 0.0)
    for group in groups:
        n = len(group)
        if n == 1:
            factors[group[0]] = 1.0
            continue
        for psu in rng.choices(group, k=n - 1):
            factors[psu] += n / (n - 1)
    return factors


def main():
    sample = load_sample(include_keys=True)
    rng = Random(SEED)
    by_fold, groups, households, totals = prepare(sample, rng)
    estimates, fallback_count, fallback_pct = evaluate(
        by_fold, households, totals, dict.fromkeys(households, 1.0))
    replicates = [
        evaluate(by_fold, households, totals, bootstrap_factors(groups, rng))[0]
        for _ in range(REPLICATES)
    ]
    rows = []
    for k, outcome in enumerate((*OUTCOMES, 'overall')):
        intervals = []
        for metric in range(3):
            percentiles = quantiles(
                [replicate[k][metric] for replicate in replicates], n=200, method='inclusive')
            intervals.extend((percentiles[4], percentiles[194]))
        rows.append((outcome, *estimates[k], *intervals, len(sample), len(households),
                     len(groups), sum(len(group) == 1 for group in groups),
                     FOLDS, REPLICATES, fallback_count, fallback_pct))

    write('geographical_adaptation_gain.csv',
          ('outcome', 'uniform_mae_pp', 'district_mae_pp', 'gag_pct',
           'uniform_mae_ci_low_pp', 'uniform_mae_ci_high_pp',
           'district_mae_ci_low_pp', 'district_mae_ci_high_pp',
           'gag_ci_low_pct', 'gag_ci_high_pct', 'households', 'psus',
           'design_strata', 'singleton_strata', 'folds', 'bootstrap_replicates',
           'fallback_households', 'fallback_weight_pct'), rows)


if __name__ == '__main__':
    main()
