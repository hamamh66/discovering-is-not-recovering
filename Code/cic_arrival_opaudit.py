# CICIoT2023 arrival: operating-point-aware audit (exploratory). usage: CIC_CACHE=<dir> python cic_arrival_opaudit.py <out.csv> <category> ...
# CICIoT2023 replication of the silent-arrival experiment (frozen protocol, 13 Dec 2026).
# usage: python cic_arrival.py <out.csv> <category> [<category> ...]   (QUICK=1 env for a code check)
import sys, os, json, time, copy, zlib, hashlib
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from farmetrics import fixed_far, margin
os.environ.setdefault("DNR_SMOKE", "0")
_nb = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Gateway_Budget.ipynb')))
_src = lambda i: ''.join(_nb['cells'][i]['source'])
G = globals()
exec(_src(1), G); exec(_src(3).split("checks=0")[0], G)
exec(_src(9).split("audit_rows, GW_DATA")[0], G); exec(_src(11), G)

CACHE = os.environ['CIC_CACHE'].rstrip('/') + '/'
CATS = ["Benign", "DDoS", "DoS", "Mirai", "Recon", "Spoofing", "Web", "BruteForce"]
X, fam, frac, src = [], [], [], []
for c in CATS:
    z = np.load(CACHE + c + ".npz"); X.append(z["X"]); fam += [c] * len(z["X"]); frac.append(z["frac"])
    src.append(np.array([c + "|" + str(f) for f in z["files"]])[z["fid"]])
X = np.vstack(X); fam = np.array(fam); frac = np.concatenate(frac); src = np.concatenate(src)
y = (fam != "Benign").astype(np.int8)
learn = frac < 0.70; test = frac > 0.71
sig = signatures(X)
overlap = np.isin(sig, np.unique(sig[learn])) & test
test = test & ~overlap
is_test = np.zeros(len(y), bool); is_test[test] = True
keep = learn | test                                    # drop the 1% gap
X, y, fam, sig, is_test, src, frac = X[keep], y[keep], fam[keep], sig[keep], is_test[keep], src[keep], frac[keep]
GD = dict(X=X, y=y, sig=sig, is_test=is_test)
PARTITION = dict(rows=int(len(y)), learn=int((~is_test).sum()), test=int(is_test.sum()), removed_test_duplicates=int(overlap.sum()),
                 per_category={c: dict(learn=int(((fam == c) & ~is_test).sum()), test=int(((fam == c) & is_test).sum())) for c in CATS},
                 within_learn_duplicate_rows=int((~is_test).sum() - len(np.unique(sig[~is_test]))))

A = CFG["batch"]; ROUNDS = 20; PREV = [0.01, 0.05, 0.25]; SEEDS = [0, 1, 2, 3, 4]
ARMS = ["sentinel_op1", "sentinel_op5", "sentinel_op10"]
QUICK = os.environ.get("QUICK") == "1"
if QUICK: SEEDS, PREV = [0], [0.05]

class AGateway(Gateway):
    def __init__(self, name, gd, fam, new, seed):
        self.name, self.rng = name, np.random.default_rng([seed, zlib.crc32(name.encode())])
        learn = self.rng.permutation(np.flatnonzero(~gd["is_test"])); test = np.flatnonzero(gd["is_test"])
        n = len(learn); self.fam = fam[learn]; self.famt = fam[test]; self.fract = frac[test]
        self.visible = self.fam != new; self.slices = []
        q1, med, q3 = np.percentile(gd["X"][learn[self.visible]], [25, 50, 75], axis=0); scale = np.where(q3 > q1, q3 - q1, 1.)
        def scale_x(x):
            with np.errstate(over="ignore", invalid="ignore"): return np.nan_to_num(np.clip((x - med) / scale, -20, 20))
        self.X = scale_x(gd["X"][learn]); self.Xt = scale_x(gd["X"][test])
        self.y, self.sig = gd["y"][learn].astype(int), gd["sig"][learn]
        self.yt, self.sigt = gd["y"][test].astype(int), gd["sig"][test]
        sub = self.rng.choice(np.flatnonzero(self.visible), min(self.visible.sum(), 600), replace=False)
        d2 = cdist(self.X[sub], self.X[sub], "sqeuclidean"); pos = d2[d2 > 0]
        self.h2 = float(np.median(pos)) if pos.size else 1.0
        self.labelled = np.zeros(n, bool); self.pseudo = {}; self.excluded = np.zeros(n, bool)
        self.maxsimL = np.zeros(n, np.float32); self.model, self.p = None, np.full(n, 0.5); self.served = 0

def clone(g):
    h = copy.copy(g)
    for k in ("labelled", "visible", "excluded", "maxsimL", "p"): setattr(h, k, getattr(g, k).copy())
    h.model = copy.deepcopy(g.model); h.rng = copy.deepcopy(g.rng); h.pseudo = {}
    return h

def pick(g, arm, a, rng):
    if arm.startswith("sentinel_op"):
        a_ = int(arm[len("sentinel_op"):]) / 100.0                  # operating-point-aware audit
        s_cal = margin(g, g.Xt[g.bencal]); thr = np.quantile(s_cal, 1 - a_, method="higher")
        cand = g.candidates(); lst = cand[margin(g, g.X[cand]) <= thr]   # records the detector would not alarm on at this target
        g.oplist = (len(lst), int((g.fam[lst] == g.newfam).sum()))
        return rng.choice(lst, min(a, len(lst)), replace=False) if len(lst) else rng.choice(cand, a, replace=False)
    if arm in ("sentinel", "mix"):
        cand = g.candidates(); ben = cand[g.p[cand] < 0.5]
        k = a if arm == "sentinel" else a // 2
        s = rng.choice(ben, min(k, len(ben)), replace=False) if len(ben) else np.array([], int)
        if len(s) == a: return s
        g.excluded[s] = True; rest = g.propose(a - len(s), "proposed", CFG["cand_cap"])["batch"]; g.excluded[s] = False
        return np.r_[s, rest].astype(int)
    if arm == "hd_random":
        cand = g.candidates(); keep = np.sort(rng.choice(len(cand), min(CFG["cand_cap"], len(cand)), replace=False)); cand = cand[keep]
        H = entropy(g.p[cand]); maxsim = g.maxsimL[cand].copy(); Z = g.X[cand]; batch = []; chosen = np.zeros(len(cand), bool)
        for _ in range(a):
            q = H * (1 - maxsim); q[chosen] = -1
            j = int(np.argmax(q)) if q.max() > 0 else int(rng.choice(np.flatnonzero(~chosen)))
            chosen[j] = True; batch.append(cand[j]); maxsim = np.maximum(maxsim, g.sim(Z, Z[[j]])[:, 0])
        return np.array(batch)
    return g.propose(a, arm, CFG["cand_cap"])["batch"]

def run(categories, out):
    rows, skipped = [], []; t0 = time.time()
    for new in categories:
        for seed in SEEDS:
            g0 = AGateway("cic", GD, fam, new, seed)
            g0.add_labels(np.random.default_rng([seed, 7]).choice(g0.candidates(), CFG["init_per_gw"], replace=False)); g0.fit()
            b1 = int(CFG["budget_frac"] * g0.visible.sum())
            while g0.labelled.sum() + A <= b1:
                g0.add_labels(g0.propose(A, "proposed", CFG["cand_cap"])["batch"]); g0.fit(); g0.served += 1
            known = [c for c in CATS if c not in ("Benign", new)]
            def metrics(g):
                yp = g.predict_test(); t = g.famt
                cal = g.fract <= 0.855                                       # benign calibration block (positions 71-85.5%)
                m = dict(recall_new=float(yp[t == new].mean()), recall_known=float(yp[np.isin(t, known)].mean()),
                         far=float(yp[t == "Benign"].mean()), macro_f1=float(f1_score(g.yt, yp)))
                m.update(fixed_far(g, t == new, np.isin(t, known), (t == "Benign") & cal, (t == "Benign") & ~cal)); return m
            gc = clone(g0); gc.visible[:] = True; gc.labelled[:] = True; gc.fit()
            ceil = {"ceil_" + k: v for k, v in metrics(gc).items() if k.startswith("recall_new") or k.startswith("far") or k == "pauc5_new"}
            g0.bencal = (g0.famt == "Benign") & (g0.fract <= 0.855); g0.newfam = new
            m0 = metrics(g0); n_ben = int((g0.fam == "Benign").sum()); new_idx = np.flatnonzero(g0.fam == new)
            print(f"[{new}] seed {seed}: phase 1 done, {int(g0.labelled.sum())} labels, recall_new={m0['recall_new']:.3f} ({time.time()-t0:.0f}s)", flush=True)
            for prev in PREV:
                n_new = max(1, int(round(prev * n_ben)))
                if n_new > len(new_idx):
                    skipped.append(dict(new=new, seed=seed, prev=prev, needed=n_new, available=len(new_idx))); continue
                arriving = np.random.default_rng([seed, int(prev * 1000), zlib.crc32(new.encode())]).choice(new_idx, n_new, replace=False)
                for arm in ARMS:
                    g = clone(g0); g.visible[arriving] = True
                    rng = np.random.default_rng([seed, zlib.crc32((new + arm).encode()), int(prev * 1000)])
                    cand = g.candidates(); ben = cand[g.p[cand] < 0.5]
                    state = dict(ceil, new=new, seed=seed, prev=prev, arm=arm, n_arrived=n_new, labels_phase1=int(g.labelled.sum()),
                                 list_benign=len(ben), missed_new=int((g.fam[ben] == new).sum()), missed_any=int((g.y[ben] == 1).sum()),
                                 arrived_conf_benign=int((g.p[arriving] < 0.05).sum()), arrived_conf_malicious=int((g.p[arriving] > 0.95).sum()))
                    rows.append(dict(state, round=0, new_labelled=0, **m0)); found = 0
                    for r in range(1, ROUNDS + 1):
                        batch = pick(g, arm, A, rng)
                        if r == 1: state.update(op_N=g.oplist[0], op_E=g.oplist[1]); rows[-1].update(op_N=g.oplist[0], op_E=g.oplist[1]); found += int((g.fam[batch] == new).sum())
                        g.add_labels(batch); g.fit(); g.served += 1
                        rows.append(dict(state, round=r, new_labelled=found, **metrics(g)))
                pd.DataFrame(rows).to_csv(out, index=False)
                print(f"[{new}] seed {seed} prev {prev}: done ({time.time()-t0:.0f}s)", flush=True)
    json.dump(dict(partition=PARTITION, skipped=skipped), open(out.replace(".csv", "_info.json"), "w"), indent=1)
    print("finished", round(time.time() - t0), "s", flush=True)

if __name__ == "__main__":
    print(json.dumps(PARTITION))
    run(sys.argv[2:], sys.argv[1])
