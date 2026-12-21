"""H. Hamam. Synthetic check of selection after one suppressed report."""
import numpy as np
from pathlib import Path
import csv

from math import comb

def counterexample():
    # Exactly one sampled error, at most 100 draws at its gateway.
    numerator=90*sum(comb(990,t-1)*comb(7920,600-t) for t in range(1,101))
    denominator=comb(9000,600)
    assert numerator*120>denominator
    assert comb(7925,500)*120<comb(8000,500)
    for m in range(500,600):
        assert 120*comb(8000-((8000-m)//100+1),m)<=comb(8000,m)
        assert 80*100>8000-m
    print(f"Exact lower bound on naive false release: {numerator/denominator:.9%}")

def boundary(limit, trials=100000):
    rng=np.random.default_rng(20261221)
    rows=[]
    for m in (600,900,1200):
        # Each gateway has 10 errors among 1,000 frozen entries.
        z=rng.multivariate_hypergeometric([10]*9+[990]*9,m,size=trials)
        x=z[:,:9]
        t=x+z[:,9:]
        mr=m-t
        xr=x.sum(axis=1)[:,None]-x
        unsafe=(80-xr)*100>8000-mr
        decisions=[]
        for den in (120,1200):
            cut=np.full(m+1,-1)
            for k in np.unique(mr):cut[k]=limit(8000,int(k),den)
            decisions.append(unsafe & (xr<=cut[mr]))
        fixed=decisions[0][:,0]
        naive,split=[a.any(axis=1) for a in decisions]
        assert np.all(~split|naive) and np.all(~fixed|naive)
        rows.append([m,trials,int(fixed.sum()),int(naive.sum()),int(split.sum())])
    return rows

def show_boundary(limit,folder):
    counterexample()
    rows=boundary(limit)
    header=['draws','trials','fixed_false','adaptive_naive_false','adaptive_split_false']
    print(*header)
    for row in rows:print(*row)
    folder.mkdir(exist_ok=True,parents=True)
    with (folder/'boundary.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)

if __name__=='__main__':
    from scope import limit
    show_boundary(limit,Path(__file__).resolve().parents[1]/'Results/Scope')
