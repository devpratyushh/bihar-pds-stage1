"""Stage 1.4–1.6. Group definitions and bootstrap conditional on cutoffs and folds."""
from random import Random
import numpy as np
import pandas as pd
from pds import TABLES, ROOT
from geographical_adaptation_gain import prepare, bootstrap_factors, SEED

def save(name,rows):
    pd.DataFrame(rows).to_csv(TABLES/('stage_1_'+name+'.csv'),index=False)

path=ROOT/'data/interim/stage_1.csv'
d=pd.read_csv(path,dtype={i:str for i in range(17)},float_precision='round_trip')
d['q']=0
grains=['rice','wheat','coarse']
for g in grains:
    d[g+'_pds']=d[g+'_free']+d[g+'_paid_pds']
    d[g]=d[g+'_pds']+d[g+'_other']
d['pds']=d[[g+'_pds' for g in grains]].sum(axis=1,min_count=3)
d['non_pds']=d.total-d.pds
cuts=[]
groups=[]
for st,x in d[d.eligible].groupby('State'):
    v=x.mpce.round(2)
    mass=x.weight.groupby(v).sum().cumsum()
    bounds=mass.index[mass.searchsorted(np.arange(1,5)*mass.iloc[-1]/5)]
    d.loc[x.index,'q']=np.searchsorted(bounds,v)+1
    for i,b in enumerate(bounds,1):
        cuts.append(dict(state=st,q=i,upper_inclusive=b,at_cut=(v==b).sum(),
                         cumulative_pct=100*mass[b]/mass.iloc[-1]))
save('cuts',cuts)
for (st,q,s),x in d[d.eligible].groupby(['State','q','Sector']):
    n=len(x)
    psus=x.FSU_Serial_No.nunique()
    ess=x.weight.sum()**2/(x.weight**2).sum()
    groups.append(dict(state=st,q=q,sector=s,n=n,psus=psus,kish_n=ess,
                       supported=n>=30 and psus>=5 and ess>=20))
save('groups',groups)
d.iloc[:,:d.columns.get_loc('q')+1].to_csv(path,index=False)
state=[]
for st,x in d.groupby('State'):
    a=x[x.food_detail]
    fields=grains+['other_cereal','total','pds','non_pds']+[g+'_pds' for g in grains]
    row={f:np.average(a[f],weights=a.weight) for f in fields}
    state.append(dict(state=st,n=len(x),observed=len(a),**row,
                      coarse_pct=100*row['coarse']/row['total'],
                      pds_rice_pct=100*row['rice_pds']/row['pds'] if row['pds'] else None))
save('states',state)
for s,x in d.groupby('Sector'):
    assert round((x.total*x.weight).sum()/(x.F_n*x.weight).sum(),2)=={'1':9.35,'2':8.02}[s]
x=d[(d.State=='10') & d.eligible].copy()
assert len(x)==17185
shares=x[grains].to_numpy()/x.total.to_numpy()[:,None]
w=x.weight.to_numpy(dtype=float)
rng=Random(SEED)
folds,strata,hh,_=prepare(zip(x.iloc[:,:16].itertuples(index=False,name=None),w,[None]*len(x),shares),rng)
psus=sorted(hh)
psu=np.searchsorted(psus,x.FSU_Serial_No)
fold=x.FSU_Serial_No.map({p:i for i,f in enumerate(folds) for p in f}).to_numpy()
district,labels=pd.factorize(x.District,sort=True)
k=len(labels)
cell=fold*k+district
group=(x.q.to_numpy()-1)*2+x.Sector.astype(int).to_numpy()-1
def evaluate(factor):
    weights=w*factor[psu]
    sums=np.stack([np.bincount(cell,weights*t,minlength=5*k)
                   for t in [1,*shares.T]],axis=1).reshape(5,k,4)
    train=sums.sum(axis=0)-sums
    state=train.sum(axis=1)
    uniform=state[:,1:]/state[:,:1]
    local=np.divide(train[:,:,1:],train[:,:,:1],where=train[:,:,:1]>0,
                    out=np.repeat(uniform[:,None,:],k,axis=1))
    u=abs(shares-uniform[fold])
    l=abs(shares-local[fold,district])
    delta=(u-l).mean(axis=1)
    output=[]
    for err in (u,l):
        avg=np.average(err,axis=0,weights=weights)*100
        output.append(np.r_[avg,avg.mean()])
    output.append(100*(output[0]-output[1])/output[0])
    def avg_by(idx,t):
        den=np.bincount(idx,weights)
        return np.divide(np.bincount(idx,weights*t)*100,den,
                         out=np.full(len(den),np.nan),where=den>0)
    return np.r_[*output,avg_by(group,delta>0.001),avg_by(group,delta< -0.001),
                 avg_by(group,abs(delta)<=0.001),avg_by(district,delta)]
point=evaluate(np.ones(len(psus)))
print(point[:12],np.bincount(group),point[12:22],flush=True)
assert abs(point[11]-9.3643189564)<1e-7
reps=[]
for _ in range(999):
    factors=bootstrap_factors(strata,rng)
    reps.append(evaluate(np.array([factors[p] for p in psus])))
lo,hi=np.nanquantile(reps,[.025,.975],axis=0)
rows=[]
def result(j,metric,domain,mask):
    a=x[mask]
    ess=a.weight.sum()**2/(a.weight**2).sum()
    npsu=a.FSU_Serial_No.nunique()
    valid=np.isfinite(np.array(reps)[:,j]).sum()
    ok=len(a)>=30 and npsu>=5 and ess>=20 and valid>=950
    rows.append(dict(metric=metric,domain=domain,n=len(a),psus=npsu,kish_n=ess,
                     valid_reps=valid,supported=ok,estimate=point[j] if ok else None,
                     low=lo[j] if ok else None,high=hi[j] if ok else None))
for j in range(12):
    result(j,['uniform_mae_pp','district_mae_pp','gain_pct'][j//4],
           (grains+['overall'])[j%4],group>=0)
for j in range(30):
    result(12+j,['improved_pct','worsened_pct','unchanged_pct'][j//10],
           'Q'+str(j%10//2+1)+('_urban' if j%2 else '_rural'),group==j%10)
for i,label in enumerate(labels):
    result(42+i,'mae_reduction_pp','district_'+label,district==i)
save('precision',rows)
old=pd.read_csv(TABLES/'gag_household_mae_by_mpce_quintile_sector.csv')
assert np.array_equal(old.households,np.bincount(group))
diff=abs(old.iloc[:,3:].to_numpy().T.flatten()-point[12:42]).max()
assert diff < 0.00000051
print('max group difference pp',diff)
print('strata, fixed',len(strata),sum(len(t)==1 for t in strata))
