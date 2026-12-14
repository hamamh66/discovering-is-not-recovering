# Draws Figures/Arrival.pdf and Figures/Discovery.pdf from Results/arrival_runs.csv. Run from the project root.
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.stats import hypergeom
plt.rcParams.update({"font.size":8,"font.family":"serif","axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42})
d=pd.read_csv('Results/arrival_runs.csv')
style={"sentinel":("Audit sample","k","-","o"),"mix":("Half audit sample","k","--","s"),"diversity":("Diversity","0.45","-","^"),
       "random":("Random","0.45","--","v"),"entropy":("Entropy","0.65","-","D"),"proposed":("Entropy $\\times$ diversity","0.65","--","x"),
       "hd_random":("Same, random shortlist","0.65",":","+")}
fig,ax=plt.subplots(2,3,figsize=(7.1,3.9),sharex=True,sharey=True)
for i,new in enumerate(["mirai","gafgyt"]):
    for j,prev in enumerate([0.01,0.05,0.25]):
        a=ax[i,j]; s=d[(d.new==new)&(d.prev==prev)]
        for arm,(lab,c,ls,mk) in style.items():
            m=s[s.arm==arm].groupby('round').recall_new.mean()
            a.plot(m.index*50,m.values,color=c,ls=ls,marker=mk,ms=2.6,lw=1,markevery=4,label=lab)
        a.set_title(f"{new.capitalize()} arrives, {int(prev*100)}% of benign pool",fontsize=8); a.set_ylim(0.35,1.02); a.grid(alpha=.25,lw=.4)
        if i==1:a.set_xlabel("Labels spent after arrival")
        if j==0:a.set_ylabel("Recall on arrived family")
h,l=ax[0,0].get_legend_handles_labels(); fig.legend(h,l,loc="lower center",ncol=4,frameon=False,fontsize=7.5,bbox_to_anchor=(.5,-.005))
fig.tight_layout(rect=(0,.09,1,1)); fig.savefig("Figures/Arrival.pdf")
# discovery: predicted (state at arrival) vs observed
sen=d[d.arm=='sentinel']; rows=[]
for (new,prev,dev,seed),g in sen.groupby(['new','prev','device','seed']):
    N=int(g.list_benign.iloc[0]); E=int(g.missed_new.iloc[0])
    for r in range(1,21):
        m=50*r; rows.append(dict(new=new,prev=prev,m=m,E=E,N=N,pred=(1-hypergeom.pmf(0,N,E,m)) if E>0 else 0.,obs=float(g[g['round']==r].new_labelled.iloc[0]>0)))
c=pd.DataFrame(rows); 
fig,ax=plt.subplots(figsize=(3.4,2.6))
for new,ls in (("mirai","-"),("gafgyt","--")):
    for prev,col in ((0.01,"0.6"),(0.05,"0.35"),(0.25,"0")):
        s=c[(c.new==new)&(c.prev==prev)].groupby('m')[['pred','obs']].mean()
        ax.plot(s.index,s.pred,color=col,ls=ls,lw=1); ax.plot(s.index[::2],s.obs[::2],color=col,marker="o" if new=="mirai" else "s",ms=3,ls="",mfc="none")
ax.set_xlabel("Audit labels drawn"); ax.set_ylabel("Share of gateways with a discovery")
ax.plot([],[],color="k",ls="-",label="Mirai arrives: exact law"); ax.plot([],[],color="k",ls="--",label="Gafgyt arrives: exact law"); ax.plot([],[],color="k",marker="o",ls="",mfc="none",ms=3,label="observed")
ax.legend(frameon=False,fontsize=6.5,loc="lower right"); ax.grid(alpha=.25,lw=.4); ax.set_ylim(0,1.03)
fig.tight_layout(); fig.savefig("Figures/Discovery.pdf")
g=c[c.m.isin([50,100,250,500,1000])].groupby('m')[['pred','obs']].mean().round(3); print(g)
print(c[c.m.isin([50,250,1000])].groupby(['new','prev','m'])[['pred','obs']].mean().round(3))
print('zero-missed configs:',c[c.m==50].groupby(['new','prev']).apply(lambda x:int((x.E==0).sum())).to_dict())
