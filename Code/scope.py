"""H. Hamam | Standalone archive replay. Requires NumPy only."""
import numpy as np
import csv, ast, math, itertools, functools
from pathlib import Path

def records(root):
    pools=[]
    with (root/'Results/pooled_lists.csv').open() as f:
        for r in csv.DictReader(f):
            if r['rule']=='entropy-list, H x D (proposed)' and r['cutoff']=='0.95':
                a=ast.literal_eval(r['per_gateway'])
                assert list(map(sum,zip(*a)))==[int(r['N']),int(r['E'])]
                pools.append(a)
    pairs=[]
    for ds in ['nb','cic']:
        with (root/f'Results/FixedFAR/{ds}_far_runs.csv').open() as f:
            for r in csv.DictReader(f):
                if r['arm'] in ('sentinel','random','diversity') and (ds=='cic' or r['new']=='mirai'):
                    pairs.append([ds,r.get('device',r['new']),r['seed'],r['prev'],int(r['round']),r['arm'],
                                  float(r['recall_new_at5']),float(r['far_eval_at5'])])
    assert len(pools)==3 and len(pairs)==(63+105)*3*21
    return pools,pairs

def passes(N,m,x,den):
    # Strict inversion at the first disallowed number of errors, epsilon=.01.
    E=x+(N-m)//100+1
    return lower_tail(N,m,x,E,den)

def lower_tail(N,m,x,E,den):
    # Integer recurrence, terminating as soon as the allocated risk is exceeded.
    if E>N-m:
        return den*sum(math.comb(m,j)*math.comb(N-m,E-j) for j in range(x+1))<=math.comb(N,E)
    term=math.comb(N-m,E)
    ceiling=math.comb(N,E)//den
    total=term
    for j in range(x):
        if total>ceiling: return False
        term=term*(m-j)*(E-j)//((j+1)*(N-m-E+j+1))
        total+=term
    return total<=ceiling

@functools.lru_cache(None)
def limit(N,m,den):
    if not 0<m<N: return -1
    x=0
    while x<m and passes(N,m,x,den): x+=1
    return x-1

def exhaustive():
    # Smaller nontrivial test at epsilon=0, delta=1/4. For each error layout
    # allow an oracle to choose any failing scope after observing the draw.
    K=2; N=30; m=28
    S=[set(range(N))]+[set(range(N))-set(range(15*k,15*k+15)) for k in range(K)]
    draws=list(map(set,itertools.combinations(range(N),m)))
    worst=0
    for counts in itertools.product(range(16),repeat=K):
        B={15*k+j for k,b in enumerate(counts) for j in range(b)}
        bad=0
        for d in draws:
            for A in S:
                n=len(A); t=len(A&d); x=len(A&d&B)
                # F_{x+1}(x) = 1 - P(all x+1 errors sampled)
                if (A-d)&B and 12*(math.comb(n,x+1)-math.comb(t,x+1))<=math.comb(n,x+1):
                    bad+=1; break
        worst=max(worst,bad)
    assert 0<worst and 4*worst<=len(draws)
    print('Worst false release, exhaustive:',worst,'/',len(draws))

def stress(pools,T=50000):
    rng=np.random.default_rng(20261220)
    rows=[]
    for seed,a in enumerate(pools):
        n,e=np.array(a).T; N=int(n.sum()); K=len(n)
        for m in (1000,1500,2000):
            print("Testing",seed,m,flush=True)
            z=rng.multivariate_hypergeometric(np.r_[e,n-e],m,size=T)
            x=z[:,:K]; t=x+z[:,K:]; X=x.sum(1)
            # One report suppressed. Ties go to lowest gateway index.
            j=x.argmax(1); ix=np.arange(T)
            nr=N-n[j]; mr=m-t[ix,j]; xr=X-x[ix,j]
            assert (t.sum(1)==m).all() and (x<=e).all()
            ok=np.zeros(T,bool)
            for k in range(K):
                for v in np.unique(mr[j==k]):
                    mask=(j==k)&(mr==v)
                    ok[mask]=xr[mask]<=limit(N-int(n[k]),int(v),120*(K+1))
            # Full-scope conservative test at unsplit risk.
            def full(s,y):
                E=int(y)+(N-m+int(s))//100+1
                if y+s>=E:return False
                return lower_tail(N,m,int(y+s),E,120)
            counts=np.unique(np.stack([m-mr,xr],1),axis=0,return_counts=True)
            safe=sum(int(c) for (s,y),c in zip(*counts) if full(s,y))
            rows.append([seed,m,limit(N,m,120),limit(N,m,1200),safe/T,ok.mean(),
                         np.mean(ok*(nr-mr)/(N-m)),np.mean((e.sum()-e[j]-xr)/(nr-mr)>.01)])
    return rows

def paired(data):
    d={}
    for ds,u,s,p,r,a,y,f in data:
        g=d.setdefault((ds,u,s,p,r),{})
        assert a not in g
        g[a]=(y,f)
    out=[]
    for ds,b,r in itertools.product(('nb','cic'),('random','diversity'),range(21)):
        w=[(u,g['sentinel'],g[b]) for (z,u,s,p,t),g in d.items() if z==ds and t==r]
        assert len(w)==(63 if ds=='nb' else 105)
        dif=np.array([100*(a[0]-c[0]) for u,a,c in w])
        A,B=np.array([(a[1]<=.05,c[1]<=.05) for u,a,c in w]).T
        per=[np.mean([v for v,(u,*_) in zip(dif,w) if u==unit]) for unit in sorted({u for u,*_ in w})]
        assert len(per)==7
        loo=[(sum(per)-v)/6 for v in per]
        out.append([ds,b,50*r,len(w),dif.mean(),min(loo),max(loo),sum(A&B),sum(A&~B),sum(~A&B),sum(~A&~B),
                    dif[A&B].mean() if any(A&B) else None])
    return out

def replay(pools,pairs,folder=None):
    exhaustive()
    for name,header,rows in [
        ('scope','seed labels complete_limit split_limit full_release subset_release yield_fraction unsafe_fraction',stress(pools)),
        ('paired','dataset comparator labels pairs difference_pp loo_min loo_max both audit_only other_only neither both_difference_pp',paired(pairs))]:
        print(header)
        for row in rows:
            if name=='scope' or row[2] in (50,250,1000):print(' '.join(str(round(float(v),5)) if isinstance(v,(float,np.floating)) else str(v) for v in row))
        if folder:
            folder.mkdir(exist_ok=True,parents=True)
            with (folder/(name+'.csv')).open('w',newline='') as f:
                writer=csv.writer(f);writer.writerow(header.split());writer.writerows(rows)

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    replay(*records(root),folder=root/'Results/Scope')
