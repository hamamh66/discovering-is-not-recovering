# Cluster-level paired inference: device (N-BaIoT) or category (CICIoT2023) as the experimental unit.
import pandas as pd, numpy as np, itertools, sys
def unit_test(diffs, B=20000, seed=0):
    x=np.asarray(diffs,float); n=len(x); obs=x.mean()
    flips=np.array(list(itertools.product([1,-1],repeat=n)))           # exact sign-flip distribution
    null=(flips*x).mean(1); p=float((null>=obs-1e-12).mean())
    rng=np.random.default_rng(seed); bs=x[rng.integers(0,n,(B,n))].mean(1)
    lo,hi=np.percentile(bs,[2.5,97.5])
    return dict(units=n,mean=obs,ci_lo=lo,ci_hi=hi,positive=int((x>0).sum()),p_signflip=p)
def run(path, unit, metrics, a='sentinel', b='random'):
    d=pd.read_csv(path); f=d[d['round']==20]; out=[]
    for m in metrics:
        w=f.pivot_table(index=[c for c in ['device','new','seen','prev','seed'] if c in f],columns='arm',values=m).reset_index()
        w['diff']=w[a]-w[b]; per=w.groupby(unit)['diff'].mean()
        r=unit_test(per.values*100); r.update(metric=m,comparison=f'{a}-{b}',per_unit={k:round(v*100,2) for k,v in per.items()}); out.append(r)
    return out
if __name__=='__main__':
    rows=[]
    for path,unit,ds in [('Results/FixedFAR/nb_far_runs.csv','device','N-BaIoT'),('Results/FixedFAR/cic_far_runs.csv','new','CICIoT2023')]:
        for r in run(path,unit,['recall_new','recall_new_at1','recall_new_at5','recall_new_at10','pauc5_new']):
            r['dataset']=ds; rows.append(r); print(ds,r['metric'],{k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items() if k not in('per_unit','dataset','metric')}); print('   ',r['per_unit'])
    pd.DataFrame(rows).to_csv('Results/FixedFAR/unit_inference.csv',index=False)
