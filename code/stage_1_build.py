"""Rebuild the private register. Run from project/."""
import os
from collections import defaultdict
import pandas as pd
import numpy as np
from pds import records, RICE, WHEAT, COARSE, DETAIL, PDS, FREE, ROOT

os.umask(0o077)
def read(level):
    rows = records(level)
    next(rows)
    for r in rows:
        yield tuple(r[:16]), r

hh = {k:i for i,(k,r) in enumerate(read(3))}
df = pd.DataFrame(list(hh), columns=next(records(3))[:16])
df['card'] = [r[36] for k,r in read(3)]
df['head_ok'] = False
heads = {k for k,r in read(2) if r[19]=='1' and all(r[j] for j in (20,21,23))}
df['head_ok'] = [k in heads and bool(r[27] and r[28]) for k,r in read(3)]
sizes = np.zeros((len(hh),4),dtype=int)
for k,r in read(15):
    if r[19] in ('A2','B2','C2'):
        i = hh[k]
        sizes[i,'FCD'.index(r[16])] = int(float(r[25]))
        if r[17]=='3':
            sizes[i,3] = int(r[-1])
assert sizes.min()>0
df[['F_n','C_n','D_n','weight']] = sizes
cost = np.zeros((len(hh),3))
for k,r in read(14):
    q,s,item,v = r[16],r[18].split('.')[0],r[19],r[20]
    if v and item!='539':
        days = 7 if s in ('6','7','12') else 365 if q=='D' or item in ('409','419','899') else 30
        cost[hh[k],'FCD'.index(q)] += float(v)*30/days
df[['food','consumables','durables']] = cost
df['mpce'] = (cost/sizes[:,:3]).sum(axis=1)
print('Spending reconstructed',flush=True)
grain = np.zeros((len(hh),11),dtype=int)
mapping = {c:3*j+(0 if c in FREE else 1 if c in PDS else 2)
           for j,g in enumerate((RICE,WHEAT,COARSE,{'122'})) for c in g}
# 122 is other cereal and has no PDS breakdown.
mapping['122']=9
seen = np.zeros(len(hh),bool)
for k,r in read(5):
    i=hh[k]
    seen[i]=True
    if r[21] and (r[18] in DETAIL or r[18]=='129'):
        grain[i,mapping.get(r[18],10)] += round(float(r[21])*1000)
assert (grain[:,:10].sum(axis=1)==grain[:,10]).all()
assert (~seen).sum()==708 and (grain[:,10]>0).sum()==256277
cols = [g+'_'+s for g in ('rice','wheat','coarse') for s in ('free','paid_pds','other')]+['other_cereal','total']
df[cols] = grain/1000
df.loc[~seen,cols] = np.nan
df['food_detail']=seen
df['eligible']=df.head_ok & (df.total>0)
for s,ref in [('1',4122),('2',6996)]:
    d=df[df.Sector==s]
    assert round(np.average(d.mpce,weights=d.weight*d.F_n))==ref
path=ROOT/'data/interim/stage_1.csv'
df.to_csv(path,index=False)
print(len(df),df[df.State=='10'].groupby(['eligible','q','Sector']).size())
