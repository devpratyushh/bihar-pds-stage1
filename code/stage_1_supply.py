"""Compare seasonal survey ratios with dated NFSA snapshots."""
import pandas as pd
import numpy as np
from pds import ROOT,TABLES,records

path=ROOT/'data/interim/stage_1.csv'
df=pd.read_csv(path,dtype={i:str for i in range(17)},float_precision='round_trip')
months={tuple(r[:16]):r[26][-4:]+'-'+r[26][:-4].zfill(2)
        for r in records(15) if r[16]=='F' and r[19] in ('A2','B2','C2')}
df['fdq_month']=[months[k] for k in df.iloc[:,:16].fillna('').itertuples(index=False,name=None)]
assert df.fdq_month.nunique()==13 and len(months)==len(df)
assert df.groupby(['FSU_Serial_No','Second_Stage_Stratum_No']).weight.nunique().max()==1
assert not df.duplicated(['FSU_Serial_No','Second_Stage_Stratum_No','Sample_Household_No']).any()
df['final_weight']=df.weight/100
df.to_csv(path,index=False)
a=pd.read_csv(ROOT/'notes/nfsa.csv',dtype={'state':str})
assert not a.duplicated(['as_of','state']).any() and len(a)==108
tot=a.iloc[:,2:7].sum(axis=1)
assert (tot-a.published_total_t).abs().max()<=1.5
for grain in ('rice','wheat','coarse'):
    a['allocated_'+grain+'_pct']=100*a[grain+'_t']/a.iloc[:,2:5].sum(axis=1).replace(0,np.nan)
    df[grain+'_pds']=df[grain+'_free']+df[grain+'_paid_pds']
# Four-month windows around observed snapshots, with late interviews in the last window.
df['as_of']=np.select([df.fdq_month<'2023-12',df.fdq_month<'2024-04'],
                      ['2023-09-09','2024-01-02'],default='2024-05-31')
out=[]
for (date,st),x in df.groupby(['as_of','State']):
    z=x[x.food_detail]
    npsu=z.FSU_Serial_No.nunique()
    ess=z.weight.sum()**2/(z.weight**2).sum()
    ok=len(z)>=30 and npsu>=5 and ess>=20
    row=dict(as_of=date,state=st,register=len(x),observed=len(z),psus=npsu,kish_n=ess,supported=ok)
    if ok:
        for c in ('rice_pds','wheat_pds','coarse_pds','total'):
            row[c+'_kg']=np.average(z[c],weights=z.weight)
        pds=sum(row[g+'_pds_kg'] for g in ('rice','wheat','coarse'))
        row['non_pds_kg']=row['total_kg']-pds
        row['reported_pds_rice_pct']=100*row['rice_pds_kg']/pds if pds else None
    out.append(row)
result=a.merge(pd.DataFrame(out),on=['as_of','state'],validate='one_to_one',how='left')
result.loc[result.register.isna(),['register','observed','psus','supported']]=[0,0,0,False]
assert len(result)==108 and result.register.sum()==261953
result.to_csv(TABLES/'stage_1_supply.csv',index=False)
print(result[result.state=='10'].to_string(index=False))
