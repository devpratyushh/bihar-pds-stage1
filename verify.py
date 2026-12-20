"""Rebuild report inputs from aggregate results only."""
import csv
from pathlib import Path

def rows(name):
    with open('evidence/'+name+'.csv') as f:
        return list(csv.DictReader(f))

states = rows('stage_1_states')
assert len(states)==36
assert sum(int(r['n']) for r in states)==261953
assert sum(int(r['observed']) for r in states)==261245
b = next(r for r in states if r['state']=='10')
assert [round(float(b[k]),2) for k in ('total','pds','non_pds')]==[51.19,15.43,35.76]
cells = rows('reconciliation')
assert len(cells)==398 and sum(float(r['old_gap_pp'])!=0 for r in cells)==22
assert all(float(r['gap_pp'])==0 for r in cells)
supply = rows('stage_1_supply')
assert len(supply)==108
bh = [r for r in supply if r['state']=='10']
assert all(round(float(r['allocated_rice_pct']),2)==80 for r in bh)
assert [round(float(r['reported_pds_rice_pct']),2) for r in bh]==[80.79,80.43,79.41]
groups = rows('stage_1_groups')
assert len(groups)==360 and sum(r['supported']=='False' for r in groups)==6
local = [r for r in groups if r['state']=='10']
assert len(local)==10 and all(r['supported']=='True' for r in local)
assert sum(int(r['n']) for r in local)==17185
p = {(r['metric'],r['domain']):r for r in rows('stage_1_precision')}
def val(metric,domain,key='estimate'):
    r=p[metric,domain]
    assert r['supported']=='True' and int(r['valid_reps'])>=950
    return float(r[key])

lines=[]
for d in ('rice','wheat','coarse','overall'):
    a,c= [val(m+'_mae_pp',d) for m in ('uniform','district')]
    g,l,h=[val('gain_pct',d,k) for k in ('estimate','low','high')]
    assert abs(100*(1-c/a)-g)<1e-8
    lines.append(fr'{d.title()} & {a:.3f} & {c:.3f} & {g:.2f}\% & {l:.2f} to {h:.2f}\% \\')
assert (round(a-c,3),round(g,2),round(l,2),round(h,2))==(.403,9.36,3.52,11.30)
Path('metrics.tex').write_text('\n'.join(lines)+'\n')
bars=[]
for i,label in enumerate(['Lowest','Second','Middle','Fourth','Highest']):
    rates=[]
    for sector in ('rural','urban'):
        domain=f'Q{i+1}_{sector}'
        x,y,z=[val(m+'_pct',domain) for m in ('improved','worsened','unchanged')]
        assert abs(x+y+z-100)<1e-6
        rates.extend([y, val('worsened_pct',domain,'low'), val('worsened_pct',domain,'high')])
    bars.append(f'{4-i}/{label}/' + '/'.join(f'{n:.1f}' for n in rates))
Path('bars.tex').write_text(r'\def\bars{'+','.join(bars)+'}\n')
food = rows('stage_1_2_linkage')[4]
assert (food['level'],food['absent_households'])==('5','708')
assert dict((r['measure'],r['households']) for r in rows('stage_1_3_totals'))['positive_detail']=='256277'
log=Path('evidence/stage_1_R.log').read_text().splitlines()
assert [round(float(x),2) for x in log[2].split()[1:]]==[4121.78,6996.25]
assert [round(float(x),2) for x in log[3].split()[1:]]==[9.35,8.02]
print('Aggregate checks passed')
