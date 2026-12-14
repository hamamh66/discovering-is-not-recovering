# N-BaIoT silent arrival: operating-point-aware audit (exploratory). usage: DNR_CACHE=<dir> python nbiot_arrival_opaudit.py <seen_family> <out.csv> [quick]
# Silent arrival of a previously unlabelled attack family.
# usage: python arrival.py <seen_family> <out.csv> [quick]
import os, sys, copy, time, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb_base as base
from nb_base import *

SEEN = sys.argv[1]; OUT = sys.argv[2]; QUICK = len(sys.argv) > 3
NEW = {"mirai": "gafgyt", "gafgyt": "mirai"}[SEEN]
A = CFG["batch"]; ROUNDS = 20; PREV = [0.01, 0.05, 0.25]; SEEDS = [0, 1, 2]
ARMS2 = ["sentinel_op1", "sentinel_op5", "sentinel_op10"]
P1_FRAC = CFG["budget_frac"]

def family_of(d):
    return np.array([f.split("/")[-2].split("_")[0] if f.count("/") == 2 else "benign" for f in d["caps"]])[d["cap"]]

class AGateway(Gateway):
    """Gateway whose initially visible pool excludes the arriving family (scaling and bandwidth use that pool only)."""
    def __init__(self, name, gd, fam, seed):
        self.name, self.rng = name, np.random.default_rng([seed, zlib.crc32(name.encode())])
        learn = self.rng.permutation(np.flatnonzero(~gd["is_test"])); test = np.flatnonzero(gd["is_test"])
        n = len(learn); self.fam = fam[learn]; self.famt = fam[test]
        self.visible = np.isin(self.fam, ["benign", SEEN]); self.slices = []
        base_ = gd["X"][learn[self.visible]]
        q1, med, q3 = np.percentile(base_, [25, 50, 75], axis=0); scale = np.where(q3 > q1, q3 - q1, 1.)
        def scale_x(x):
            with np.errstate(over="ignore"): z = np.clip((x - med) / scale, -20, 20)
            return z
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
    cand = g.candidates()
    if arm == "sentinel" or arm == "mix":
        ben = cand[g.p[cand] < 0.5]                       # predicted-benign list
        k = a if arm == "sentinel" else a // 2
        s = rng.choice(ben, min(k, len(ben)), replace=False) if len(ben) else np.array([], int)
        if len(s) == a: return s
        g.excluded[s] = True                              # keep the two halves disjoint
        rest = g.propose(a - len(s), "proposed", CFG["cand_cap"])["batch"]
        g.excluded[s] = False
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

from farmetrics import fixed_far, margin
def calib_split(g):
    h = (g.sigt.astype(np.uint64) * np.uint64(2654435761)) % np.uint64(2**32)
    return (h.astype(np.float64) / 2**32) < 0.5                       # benign calibration half, by signature
def metrics(g):
    yp = g.predict_test(); t = g.famt; cal = calib_split(g)
    m = dict(recall_new=float(yp[t == NEW].mean()), recall_seen=float(yp[t == SEEN].mean()),
             far=float(yp[t == "benign"].mean()), macro_f1=float(f1_score(g.yt, yp)))
    m.update(fixed_far(g, t == NEW, t == SEEN, (t == "benign") & cal, (t == "benign") & ~cal)); return m

rows = []; t0 = time.time()
devices = [k for k, d in DATA.items() if {"mirai", "gafgyt"} <= set(family_of(d))]
if QUICK: devices, SEEDS, PREV = devices[:1], [0], [0.01]
for seed in SEEDS:
    for name in devices:
        fam = family_of(DATA[name]); g0 = AGateway(name, GW_DATA[name], fam, seed)
        # ---- phase 1: the arriving family does not exist yet ---------------------
        g0.add_labels(np.random.default_rng([seed, 7]).choice(g0.candidates(), CFG["init_per_gw"], replace=False)); g0.fit()
        b1 = int(P1_FRAC * g0.visible.sum())
        while g0.labelled.sum() + A <= b1:
            g0.add_labels(g0.propose(A, "proposed", CFG["cand_cap"])["batch"]); g0.fit(); g0.served += 1
        gc = clone(g0); gc.visible[:] = True; gc.labelled[:] = True; gc.fit()
        ceil = {"ceil_" + k: v for k, v in metrics(gc).items() if k.startswith("recall_new") or k.startswith("far") or k == "pauc5_new"}
        g0.bencal = (g0.famt == "benign") & calib_split(g0); g0.newfam = NEW
        m0 = metrics(g0); n_ben = int((g0.fam == "benign").sum()); new_idx = np.flatnonzero(g0.fam == NEW)
        for prev in PREV:
            n_new = max(1, int(round(prev * n_ben)))
            arriving = np.random.default_rng([seed, int(prev * 1000), zlib.crc32(name.encode())]).choice(new_idx, n_new, replace=False)
            for arm in ARMS2:
                g = clone(g0); g.visible[arriving] = True
                rng = np.random.default_rng([seed, zlib.crc32((name + arm).encode()), int(prev * 1000)])
                cand = g.candidates(); ben = cand[g.p[cand] < 0.5]
                state = dict(ceil, seen=SEEN, new=NEW, device=name, seed=seed, prev=prev, arm=arm, n_arrived=n_new,
                             labels_phase1=int(g.labelled.sum()), list_benign=len(ben),
                             missed_new=int((g.fam[ben] == NEW).sum()), missed_any=int((g.y[ben] == 1).sum()),
                             arrived_conf_benign=int((g.p[arriving] < 0.05).sum()),
                             arrived_uncertain=int(((g.p[arriving] >= 0.05) & (g.p[arriving] <= 0.95)).sum()),
                             arrived_conf_malicious=int((g.p[arriving] > 0.95).sum()))
                rows.append(dict(state, round=0, new_labelled=0, **m0)); found = 0
                for r in range(1, ROUNDS + 1):
                    batch = pick(g, arm, A, rng)
                    if r == 1: state.update(op_N=g.oplist[0], op_E=g.oplist[1]); rows[-1].update(op_N=g.oplist[0], op_E=g.oplist[1]); found += int((g.fam[batch] == NEW).sum())
                    g.add_labels(batch); g.fit(); g.served += 1
                    rows.append(dict(state, round=r, new_labelled=found, **metrics(g)))
            pd.DataFrame(rows).to_csv(OUT, index=False)
            print(f"[{SEEN}->{NEW}] seed {seed} {name} prev {prev}: {time.time()-t0:.0f}s", flush=True)
print("finished", round(time.time() - t0), "s")
