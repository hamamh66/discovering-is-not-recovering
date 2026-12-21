"""Pooled audit over lossy links and untrusted gateways.

Exact finite-population calculations on the predicted-benign lists archived in
Results/pooled_lists.csv (entropy-shortlist product rule, cutoff 0.95). No model is
trained. Five tables are written to Results/Network/ and a summary is printed.

    python Code/lossy_audit.py [project_root]

Tables
  retransmission.csv          probability that a gateway is absent from a look when each of its
                              three messages is lost with probability p and resent up to r times
  absent_gateways.csv         release probability of one pooled look of M inspections on the
                              archived lists, exact over all response patterns, for three rules:
                              fixed sample, top-up among responders, unreported counted as errors
  missing_as_error_scaling.csv  release probability of an error-free list under the
                              missing-as-error rule, for K equal gateways
  outcome_dependent_silence.csv  simulated false-release rate of the responder rule when gateways
                              withhold reports whose sample contains a missed attack
"""
import ast, csv, functools, itertools, math, os, sys
import numpy as np
from scipy.stats import binom, hypergeom

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "Results", "Network"); os.makedirs(OUT, exist_ok=True)
EPS, DELTA, M = 0.01, 0.05 / 6, 1000   # tolerance, failure allocation of one look, look size


@functools.lru_cache(maxsize=None)
def x_max(N, m, scope, shift=0):
    """Largest reported error count x for which the remainder of `scope` records is released.
    The upper bound is evaluated at x + shift, where shift counts inspections that were drawn
    but not reported. Returns -1 if no count releases."""
    if m <= 0 or scope <= 0: return -1
    e0 = math.floor(EPS * scope); x = -1
    while x + 1 + shift <= m and hypergeom.cdf(x + 1 + shift, N, x + 1 + e0 + 1, m) <= DELTA:
        x += 1
    return x


def release(N, E, m, scope=None, shift=0):
    """Probability that a uniform sample of m from N (E errors) is released."""
    xm = x_max(N, m, N - m if scope is None else scope, shift)
    return 0.0 if xm < 0 else float(hypergeom.cdf(xm, N, E, m))


def load_lists():
    out = []
    with open(os.path.join(ROOT, "Results", "pooled_lists.csv")) as f:
        for r in csv.DictReader(f):
            if r["rule"] == "entropy-list, H x D (proposed)" and r["cutoff"] == "0.95":
                pg = ast.literal_eval(r["per_gateway"])
                out.append((int(r["seed"]), [a for a, _ in pg], [b for _, b in pg]))
    return out


def write(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
    print(f"wrote Results/Network/{name} ({len(rows)} rows)", flush=True)


# 1. Retransmission: three messages per gateway and look, each lost independently with probability p.
rows = []
for p in (0.05, 0.10, 0.20, 0.30):
    for r in (0, 1, 2, 3):
        fail = p ** (r + 1); q = 1 - (1 - fail) ** 3
        for K in (9, 100):
            rows.append((p, r, K, round(q, 8), round((1 - q) ** K, 6), round(3 * K * (1 - fail) / (1 - p), 2)))
write("retransmission.csv", ["p_loss", "retries", "K", "q_gateway_absent", "p_all_respond", "max_expected_messages"], rows)

# 2. Absent gateways on the archived lists. Absence is independent of the sample (lost links).
rows = []
for seed, Nk, Ek in load_lists():
    K, N, E = len(Nk), sum(Nk), sum(Ek)
    print(f"seed {seed}: N={N} E={E} look={M}", flush=True)
    for q in (0.0, 0.02, 0.10, 0.30):
        fixed = topup = mae = extra = 0.0
        for pat in itertools.product((0, 1), repeat=K):
            pr = float(np.prod([(1 - q) if a else q for a in pat]))
            if pr < 1e-14: continue
            NR = sum(n for n, a in zip(Nk, pat) if a); ER = sum(e for e, a in zip(Ek, pat) if a)
            if NR <= M: continue
            topup += pr * release(NR, ER, M)                        # responders, sample topped up to M
            mR = np.arange(max(0, M - (N - NR)), min(M, NR) + 1)
            w = hypergeom.pmf(mR, N, NR, M); keep = w > 1e-14
            extra += pr * float(np.sum(w[keep] * (M - mR[keep])))
            for mr, ww in zip(mR[keep], w[keep]):
                mr = int(mr)
                fixed += pr * ww * release(NR, ER, mr)                # responders, no top-up
                xm = x_max(N, M, N - mr, M - mr)                     # unreported counted as errors
                if xm >= 0: mae += pr * ww * float(hypergeom.cdf(xm, NR, ER, mr))
        rows.append((seed, N, E, M, q, round(fixed, 5), round(topup, 5), round(extra, 1), round(mae, 5)))
        print(f"  q={q}: fixed={fixed:.4f} top-up={topup:.4f} (extra {extra:.1f}) missing-as-error={mae:.4f}", flush=True)
write("absent_gateways.csv", ["seed", "N", "E", "look", "q_absent", "release_fixed", "release_topup",
                              "expected_topup_labels", "release_missing_as_error"], rows)

# 3. Missing-as-error on an error-free list of 27,000 records spread over K equal gateways.
N = 27000; rows = []
for K in (9, 100, 1000):
    nk = N // K
    for m in (500, 1000, 2000, 4000):
        for q in (0.001, 0.005, 0.02):
            J = np.arange(0, K + 1); pj = binom.pmf(J, K, q); tot = 0.0
            for j, pjj in zip(J, pj):
                if pjj < 1e-13: continue
                Nm = int(j) * nk                                     # records at silent gateways
                s = np.arange(max(0, m - (N - Nm)), min(m, Nm) + 1)  # unreported inspections
                w = hypergeom.pmf(s, N, Nm, m)
                ok = np.array([x_max(N, m, N - (m - int(ss)), int(ss)) >= 0 for ss in s])
                tot += pjj * float(np.sum(w[ok]))
            rows.append((K, m, q, round(tot, 5)))
    print(f"  K={K} done", flush=True)
write("missing_as_error_scaling.csv", ["K", "look", "q_silent", "release_probability"], rows)

# 4. Checks: the mean number of uniform inspections before the first missed attack is (N+1)/(E+1).
for N_, E_ in ((3200, 22), (500, 1), (28759, 82)):
    surv = hypergeom.pmf(0, N_, E_, np.arange(0, N_ - E_ + 1))     # P(T > t), t = 0..N-E
    assert abs(surv.sum() - (N_ + 1) / (E_ + 1)) < 1e-6
print("expectation check passed", flush=True)

# 5. Outcome-dependent silence: a gateway withholds its report whenever its sample holds an error.
#    The responder rule is compared with the conservative rule on the same draws.
rng = np.random.default_rng(0); K, nk, ek, m, trials = 300, 100, 2, 1000, 2000
N = K * nk; arr = np.repeat(np.arange(K), nk); bad = cons = 0
for t in range(trials):
    mk = np.bincount(rng.permutation(arr)[:m], minlength=K)
    x = rng.hypergeometric(ek, nk - ek, mk)
    R = x == 0; NR, mR = int(R.sum()) * nk, int(mk[R].sum())
    if x_max(NR, mR, NR - mR) >= 0 and int(R.sum()) * ek > math.floor(EPS * (NR - mR)): bad += 1
    if x_max(N, m, N - mR, m - mR) >= 0: cons += 1
    if (t + 1) % 500 == 0: print(f"  simulation {t + 1}/{trials}", flush=True)
write("outcome_dependent_silence.csv",
      ["K", "N_k", "E_k", "look", "trials", "responder_rule_false_release_rate", "conservative_rule_release_rate", "nominal_delta"],
      [(K, nk, ek, m, trials, bad / trials, cons / trials, round(DELTA, 5))])
print(f"outcome-dependent silence: responder rule false release {bad / trials:.4f}, "
      f"conservative rule release {cons / trials:.4f} (nominal {DELTA:.4f})", flush=True)
