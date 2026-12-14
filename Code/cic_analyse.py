import pandas as pd, numpy as np
from scipy.stats import wilcoxon, hypergeom
pd.set_option('display.width',250)
d=pd.read_csv("Results/CICIoT2023/arrival_runs.csv")
f=d[d['round']==20]; k=['new','prev','seed']
w=f.pivot_table(index=k,columns='arm',values='recall_new')
diff=(w.sentinel-w.random); print('configs',len(diff),'mean diff pp',round(diff.mean()*100,2))
print('wilcoxon one-sided', wilcoxon(w.sentinel,w.random,alternative='greater',zero_method='wilcox'))
pc=diff.groupby(level='new').mean()*100; print('per-category mean diff (pp)'); print(pc.round(2)); print('positive categories', int((pc>0).sum()),'of',len(pc))
order=['sentinel','mix','diversity','random','entropy','proposed','hd_random']
t=f.pivot_table(index=['new','prev'],columns='arm',values='recall_new')[order]*100; print(t.round(1))
print('mean',t.mean().round(1).to_dict())
print('P10 config', (f.groupby('arm').recall_new.quantile(.1)*100).round(1)[order].to_dict())
print('min config', (f.groupby('arm').recall_new.min()*100).round(1)[order].to_dict())
print('FAR %', (f.groupby('arm').far.mean()*100).round(1)[order].to_dict())
print('known recall %', (f.groupby('arm').recall_known.mean()*100).round(2)[order].to_dict())
print('macroF1 %', (f.groupby('arm').macro_f1.mean()*100).round(2)[order].to_dict())
s=d[(d['round']==0)&(d.arm=='sentinel')]
print(s.groupby('new')[['n_arrived','list_benign','missed_new','arrived_conf_benign','recall_new','far','recall_known']].mean().round(3))
print('FAR at arrival by category', (s.groupby('new').far.mean()*100).round(1).to_dict())
for r in (1,2,5,10):
    print(r*50, (d[d['round']==r].groupby('arm').recall_new.mean()*100).round(1)[order].to_dict())
# discovery calibration
rows=[]
for (new,prev,seed),g in d[d.arm=='sentinel'].groupby(['new','prev','seed']):
    N=int(g.list_benign.iloc[0]); E=int(g.missed_new.iloc[0])
    for r in (1,5,20):
        rows.append(dict(m=50*r,E=E,pred=(1-hypergeom.pmf(0,N,E,50*r)) if E>0 else 0.,obs=float(g[g['round']==r].new_labelled.iloc[0]>0)))
c=pd.DataFrame(rows); print(c.groupby('m')[['pred','obs']].mean().round(3)); print('configs with E=0:',int((c[c.m==50].E==0).sum()))
def first(g):
    h=g[g.new_labelled>0]; return h['round'].min()*50 if len(h) else np.nan
fd=d.groupby(['new','prev','seed','arm']).apply(first).rename('first').reset_index()
print('median labels to first discovery', fd.groupby('arm')['first'].median()[order].to_dict()); print('never found share', fd.groupby('arm')['first'].apply(lambda x:x.isna().mean()).round(3)[order].to_dict())
