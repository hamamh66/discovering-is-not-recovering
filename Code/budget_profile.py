"""Paired post hoc contrasts across all saved positive annotation budgets."""
import pandas as pd
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'Results'/'FixedFAR'
rows=[]
for ds,unit in [('nb','device'),('cic','new')]:
    keys=list(dict.fromkeys([unit,'new','seed','prev','round']))
    d=pd.concat([pd.read_csv(root/f'{ds}_{kind}_runs.csv') for kind in ['opaudit','far']])
    for a in [1,5,10]:
        r=d.pivot(index=keys,columns='arm',values=f'recall_new_at{a}')
        f=d.pivot(index=keys,columns='arm',values=f'far_eval_at{a}')
        assert len(r)==(126 if ds=='nb' else 105)*21 and not (r.isna()|f.isna()).any().any()
        for base in ['sentinel','random']:
            op=f'sentinel_op{a}'
            x=pd.DataFrame({'rec':r[op]-r[base],'far':f[op]-f[base]})*100
            assert x.xs(0,level='round').abs().max().max()<1e-8
            x=x[x.index.get_level_values('round')>0]
            u=x.groupby(level=unit).mean()
            b=x.groupby(level='round').mean()
            loo=(u.rec.sum()-u.rec)/6
            assert len(u)==7 and len(b)==20
            rows.append([ds,a,base,u.rec.mean(),u.far.mean(),loo.min(),loo.max(),b.rec.min(),b.rec.max(),int((b.rec>0).sum())])
res=pd.DataFrame(rows,columns='data target comparator recall_pp far_pp omit_min omit_max budget_min budget_max wins'.split())
res.to_csv(root/'budget_profile.csv',index=False)
print(res[res.target==5].round(3).to_string(index=False))
