# Fixed false-alarm operating points (post hoc supplementary analysis).
import numpy as np
ALPHAS = (0.01, 0.05, 0.10)

def margin(g, X):
    if g.model is None: return np.full(len(X), np.log(g.const / (1 - g.const)))
    return X @ g.model.w[:-1] + g.model.w[-1]

def pauc(s_pos, s_neg, max_fpr=0.05):
    """Mean recall over FPR in [0, max_fpr] (area / max_fpr), ties counted half."""
    neg = np.sort(s_neg)[::-1]; n = len(neg); k = max(1, int(np.floor(max_fpr * n)))
    # recall at each of the k admissible thresholds just above the j-th highest negative
    thr = neg[:k]
    rec = np.array([(s_pos > t).mean() + 0.5 * (s_pos == t).mean() for t in thr])
    return float(rec.mean())

def fixed_far(g, new_mask, known_mask, ben_cal, ben_ev, alphas=ALPHAS):
    s = margin(g, g.Xt); out = {}
    sc = s[ben_cal]
    for a in alphas:
        thr = np.quantile(sc, 1 - a, method="higher")
        p = s > thr; tag = f"{int(round(a*100))}"
        out[f"recall_new_at{tag}"] = float(p[new_mask].mean())
        out[f"recall_known_at{tag}"] = float(p[known_mask].mean())
        out[f"far_eval_at{tag}"] = float(p[ben_ev].mean())
    out["pauc5_new"] = pauc(s[new_mask], s[ben_ev], 0.05)
    return out
