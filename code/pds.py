"""Estimate weighted cereal sourcing only after both published MPCE checks pass."""
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw/hces'
TABLES = ROOT / 'outputs/tables'
# FDQ 5.1, pp. 24–25. Parent quantities already include dropdown components.
# stage_1_3.py checks the identities against every household and item 129.
FREE = {'061', '062', '070'}
PDS = FREE | {'101', '107', '001'}
RICE = {'061', '101', '102', '103', '105', '106'}
WHEAT = {'062', '107', '108', '110', '111', '112', '114'}
COARSE = {'001', '002', '070'}
DETAIL = RICE | WHEAT | COARSE | {'122'}

def records(level):
    path, = RAW.glob(f'LEVEL - {level:02d}*')
    with path.open(newline='') as handle:
        yield from csv.reader(handle)

def write(name, header, rows):
    with (TABLES / name).open('w') as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)

def main():
    with (TABLES / 'mpce_section_benchmark.csv').open() as handle:
        gate = list(csv.DictReader(handle))
    if len(gate) != 2 or any(row['passes_rounding'] != 'True' for row in gate):
        raise SystemExit('MPCE gate failed. No PDS estimates generated.')
    household = {}
    stream = records(3)
    header = next(stream)
    card_index = header.index('Ration_Card_Type')
    for row in stream:
        household[tuple(row[:16])] = row[card_index]
    weight = {}
    stream = records(15)
    next(stream)
    for row in stream:
        if row[17] == '3' and row[19] in ('A2', 'B2', 'C2'):
            weight[tuple(row[:16])] = int(row[-1])
    quantities = defaultdict(lambda: [0] * 8)
    stream = records(5)
    next(stream)
    for row in stream:
        code = row[18]
        if code not in DETAIL and code != '129':
            continue
        if not row[21]:
            continue
        key = tuple(row[:16])
        quantity = Decimal(row[21]) * 1000
        if quantity < 0 or quantity != int(quantity):
            raise ValueError('Unexpected cereal quantity outside the nonnegative gram grid.')
        amount = int(quantity)
        bins = quantities[key]
        if code == '129':
            bins[7] += amount
            continue
        bins[code in PDS] += amount
        if code in FREE:
            bins[2] += amount
        if code in RICE:
            bins[3] += amount
        if code in WHEAT:
            bins[4] += amount
        if code in COARSE:
            bins[5] += amount
        if code == '122':
            bins[6] += amount
    groups = defaultdict(lambda: [0] * 8)
    states = defaultdict(lambda: [0] * 6)
    for key, card in household.items():
        state, sector = key[4], key[3]
        nonpds, pds, free, rice, wheat, coarse, other, subtotal = quantities[key]
        w = weight[key]
        tally = states[state]
        for i, value in enumerate((w, rice*w, wheat*w, coarse*w, other*w, 1)):
            tally[i] += value
        if not pds:
            continue
        t = groups[state, sector, card]
        alternate_includes_free = pds < subtotal
        alternate_excludes_free = pds < subtotal + free
        for i, value in enumerate((1,w,w*(nonpds>0),w*alternate_includes_free,
                                   w*alternate_excludes_free,subtotal==nonpds+pds,
                                   subtotal+free==nonpds+pds, subtotal==0)):
            t[i] += value
    write('pds_inframarginality.csv',
          ('state','sector','card_type','n_pds','under_30','detail_share','subtotal_share',
           'subtotal_plus_free_share','detail_matches_subtotal_n','detail_matches_subtotal_plus_free_n',
           'subtotal_zero_or_missing_n'),
          ((*k,n,n<30,detail/w,sub/w,plus/w,a,b,missing)
           for k, (n,w,detail,sub,plus,a,b,missing) in sorted(groups.items())))
    write('cereal_composition.csv',
          ('state','households','rice_kg_per_household','wheat_kg_per_household',
           'coarse_kg_per_household','other_kg_per_household'),
          ((k,n,*[amount/(1000*w) for amount in (r,wh,c,o)])
           for k,(w,r,wh,c,o,n) in sorted(states.items())))

if __name__ == '__main__':
    main()
