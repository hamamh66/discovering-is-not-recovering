# Unit-level comparison of the operating-point-aware audit. Run from the project root.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np
from unit_inference import unit_test
from scipy.stats import hypergeom
pd.set_option('display.width',250)
out=[]
for name,opf,farf,unit in [('N-BaIoT',['Results/FixedFAR/nb_opaudit_runs.csv'],'Results/FixedFAR/nb_far_runs.csv','device'),('CICIoT2023',['Results/FixedFAR/cic_opaudit_runs.csv'],'Results/FixedFAR/cic_far_runs.csv','new')]:
    op=pd.concat(map(pd.read_csv,opf)); far=pd.read_csv(farf)
    keys=[c for c in ['device','new','prev','seed'] if c in far]
    z0=far[(far['round']==0)&(far.arm=='sentinel')].set_index(keys); z1=op[(op['round']==0)&(op.arm=='sentinel_op5')].set_index(keys)
    print(name,'phase-1 identical:', float((z0.recall_new_at5-z1.recall_new_at5).abs().max()))
    for a in (1,5,10):
        o=op[op.arm==f'sentinel_op{a}']; base=far[far.arm.isin(['sentinel','random'])]
        for r in (1,2,5,10,20):
            m=o[o['round']==r].set_index(keys)[f'recall_new_at{a}']
            for b in ('sentinel','random'):
                bb=base[(base['round']==r)&(base.arm==b)].set_index(keys)[f'recall_new_at{a}']
                d=(m-bb).groupby(level=unit).mean()*100; t=unit_test(d.values)
                out.append(dict(dataset=name,target=a,labels=50*r,vs=b,mean=t['mean'],ci_lo=t['ci_lo'],ci_hi=t['ci_hi'],positive=t['positive'],p=t['p_signflip'],
                                op_recall=m.mean()*100,base_recall=bb.mean()*100))
        f=o[o['round']==20]
        print(name,a,'op recall',round(f[f'recall_new_at{a}'].mean()*100,1),'achieved FAR',round(f[f'far_eval_at{a}'].mean()*100,2),
              'list N',int(o[o['round']==0].op_N.mean()),'E',round(o[o['round']==0].op_E.mean(),1))
res=pd.DataFrame(out); res.to_csv('Results/FixedFAR/opaudit_unit_inference.csv',index=False)
print(res[res.labels.isin([50,250,1000])].round(2).to_string())
