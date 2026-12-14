# Post hoc diagnostic: overlap of CICIoT2023 attack categories with benign traffic.
import numpy as np, pandas as pd
from sklearn.neighbors import NearestNeighbors
from sklearn.ensemble import RandomForestClassifier
import os; C=os.environ['CIC_CACHE'].rstrip('/')+'/'
def load(c):
    z=np.load(C+c+'.npz'); return np.nan_to_num(np.clip(z['X'],-1e30,1e30)), z['frac']
Xb,fb=load('Benign'); rows=[]; pos=[]
for c in ["DDoS","DoS","Mirai","Recon","Spoofing","Web","BruteForce"]:
    Xa,fa=load(c)
    L=np.r_[fb<.70, fa<.70]; X=np.vstack([Xb,Xa]); y=np.r_[np.zeros(len(Xb)),np.ones(len(Xa))]; fr=np.r_[fb,fa]
    q1,med,q3=np.percentile(X[L],[25,50,75],axis=0); sc=np.where(q3>q1,q3-q1,1.); Z=np.clip((X-med)/sc,-20,20)
    nn=NearestNeighbors(n_neighbors=11).fit(Z); _,idx=nn.kneighbors(Z[y==1])
    share=(y[idx[:,1:]]==0).mean(1); benign_like=share>=0.5
    rf=RandomForestClassifier(200,random_state=0,n_jobs=2).fit(Z[L],y[L]); s=rf.predict_proba(Z)[:,1]
    cal=(y==0)&(fr>.71)&(fr<=.855); ev=(fr>.855); thr=np.quantile(s[cal],.95,method='higher')
    rec=float((s[ev&(y==1)]>thr).mean()); far=float((s[ev&(y==0)]>thr).mean())
    dec=np.histogram(fa[benign_like],bins=10,range=(0,1))[0]; dec=dec/max(dec.sum(),1)
    rows.append(dict(category=c,rows=int(len(Xa)),benign_like_share=float(benign_like.mean()),mean_benign_neighbour_share=float(share.mean()),
                     rf_recall_at5=rec,rf_far_eval=far,benign_like_first_decile=float(dec[0]),benign_like_max_decile=float(dec.max())))
    pos.append(dict(category=c,**{f"d{i}":float(v) for i,v in enumerate(dec)}))
    print(rows[-1],flush=True)
pd.DataFrame(rows).to_csv('Results/FixedFAR/overlap_diagnostic.csv',index=False); pd.DataFrame(pos).to_csv('Results/FixedFAR/overlap_positions.csv',index=False)
