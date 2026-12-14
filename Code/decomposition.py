import pandas as pd, numpy as np, sys
def decomp(d, fam_col, a=5):
    z=d[d['round']==0][[fam_col,'prev','seed','arm',f'recall_new_at{a}',f'ceil_recall_new_at{a}']+(['device'] if 'device' in d else [])]
    keys=[c for c in ['device',fam_col,'prev','seed','arm'] if c in d]
    f=d[d['round']==20][keys+[f'recall_new_at{a}','new_labelled']].merge(z,on=keys,suffixes=('','_0'))
    f['dR']=f[f'recall_new_at{a}']-f[f'recall_new_at{a}_0']; f['G']=f[f'ceil_recall_new_at{a}']-f[f'recall_new_at{a}_0']; f['D']=f.new_labelled>0
    rows=[]
    for (fam,arm),g in f.groupby([fam_col,'arm']):
        rows.append(dict(fam=fam,arm=arm,n=len(g),R0=g[f'recall_new_at{a}_0'].mean(),ceil=g[f'ceil_recall_new_at{a}'].mean(),G=g.G.mean(),PD=g.D.mean(),
                         dR=g.dR.mean(),dR_D=g[g.D].dR.mean() if g.D.any() else np.nan,dR_noD=g[~g.D].dR.mean() if (~g.D).any() else np.nan,
                         reference_mix=g.G.where(g.D,g.dR).mean(),viol=float((g.dR>g.G+1e-9).mean())))
    return pd.DataFrame(rows), f
if __name__=='__main__':
    pd.set_option('display.width',250)
    d=pd.read_csv('Results/FixedFAR/cic_far_runs.csv'); r,f=decomp(d,'new')
    r[['R0','ceil','G','dR','dR_D','dR_noD','reference_mix']]*=100
    print(r[r.arm.isin(['sentinel','random','entropy','diversity'])].round(2).to_string())
    print('share of configurations with dR above full-label headroom', round(float((f.dR>f.G+1e-9).mean()),3))
