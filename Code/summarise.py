"""Recompute tables from the archived run-level ledger and paired device scores."""
from pathlib import Path
import json,numpy as np,pandas as pd
root=Path(__file__).resolve().parents[1]
r=root/'Results'
def read(f):return json.loads(f.read_text())
df=pd.DataFrame([read(f) for f in sorted(r.glob('[012]_*.json'))])
assert not df.cap_stop.any() and all(df.labels_used<=df.budget)
assert all(df.bytes<=read(r/'config.json')['config']['byte_cap'])
A=df.query('slices==1').copy()
A['verified']=[sum(o['released'] for o in a) for a in A.audit]
A['inspections']=[a['audit'] for a in A.labels]
A['sig']=[np.mean(list(d.values())) for d in A.f1_signature]
A['weakest']=A.f1.map(lambda d:min(d,key=d.get))
A[['arm','seed','f1_mean','sig','f1_worst','weakest','labels_used','unused','bytes','inspections','verified']].to_csv(r/'seed_metrics.csv',index=False)
summary=A.groupby('arm').agg(n=('seed','size'),mean=('f1_mean','mean'),sd=('f1_mean','std'),weakest=('f1_worst','mean'),signature=('sig','mean'),labels=('labels_used','mean'),bytes=('bytes','mean'),inspected=('inspections','mean'),released=('verified','mean'))
print(summary.round(6).to_string());summary.to_csv(r/'primary_table.csv')
audit=pd.DataFrame([dict(seed=a.seed,arm=a.arm,**item) for a in A.itertuples() for item in a.audit])
audit.to_csv(r/'audit_report.csv',index=False)
dev=pd.DataFrame([dict(seed=a.seed,arm=a.arm,device=d,score=s,grants=a.served[d]) for a in A.itertuples() for d,s in a.f1.items()])
dev.to_csv(r/'device_runs.csv',index=False)
pairs=dev.pivot(index=['device','seed'],columns='arm',values='score')
for ref in ['entropy_only','reserve_direct','audit_labels_only']:
 if ref not in pairs:continue
 diff=(pairs.proposed-pairs[ref]).dropna()*100
 print(ref,'per seed',diff.groupby(level=1).mean().round(5).tolist(),'mean/median/wins',diff.mean(),diff.median(),(diff>0).sum(),len(diff),'top3',diff.nlargest(3).sum()/len(diff))
for seed,g in A.groupby('seed'):
 a=g.set_index('arm')
 if 'audit_labels_only' in a.index:
  for k in ('labels','trace','audit','bytes'):assert a.loc['proposed',k]==a.loc['audit_labels_only',k]
pairs.to_csv(r/'paired_scores.csv')
H=df.query('slices>1').copy()
if len(H):
 for seed,g in H.groupby('seed'):
  tr=g.loc[g.protocol=='full','trace'].iloc[0]
  for i,a in g.iterrows():
   assert len(tr)==len(a.trace)
   H.loc[i,'agreement']=np.mean([x==y for x,y in zip(a.trace,tr)])
   if a.protocol=='delta' and a.tau==0:assert tr==a.trace
 H[['seed','protocol','tau','f1_mean','f1_worst','bytes','agreement','rounds','certified_grants','max_local_loss']].to_csv(r/'h3.csv',index=False)
 print(H.groupby(['protocol','tau'])[['f1_mean','bytes','agreement','certified_grants','max_local_loss']].mean().round(6))
