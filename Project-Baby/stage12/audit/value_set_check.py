"""Comparator-free check: learn, per linear form, the SET of values seen on proven prerequisites,
then greedily keep the fewest such restrictions that exclude every proven non-prerequisite.
No '==', '<' or '>' is supplied. Uses only the facts in Baby's own final checkpoints."""
import pickle, sys
from itertools import product
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage12.learner import TUPLES
from stage12.study import family
vals = np.array([[*TUPLES[i // 64], *TUPLES[i % 64]] for i in range(4096)], np.int16).T
coef = np.array([c for c in product((-1, 0, 1), repeat=6) if any(c)], np.int16)
keep = [k for k, c in enumerate(coef) if c[np.flatnonzero(c)[0]] > 0]      # drop sign duplicates
coef = coef[keep]; sums = coef @ vals; size = (coef != 0).sum(1)
order = np.argsort(size, kind="stable"); sums, size = sums[order], size[order]
def learn(yes, no, hull):
    lits = []
    for k in range(len(sums)):
        seen = np.unique(sums[k, yes])
        if hull: ok = (sums[k] >= seen.min()) & (sums[k] <= seen.max())
        else: ok = np.isin(sums[k], seen)
        lits.append(ok)
    lits = np.array(lits); left = np.ones(len(no), bool); chosen = []
    while left.any():
        gain = (~lits[:, no][:, left]).sum(1) / (1.0 + 0.5 * size)
        k = int(np.argmax(gain))
        if gain[k] == 0: break
        chosen.append(k); left &= lits[k, no]
    pred = np.ones(4096, bool)
    for k in chosen: pred &= lits[k]
    return pred, len(chosen), int(left.sum())
for f in ("s1", "s2", "s3", "alpha", "beta", "toddler"):
    out = {False: [], True: []}
    for l in range(60001, 60025):
        r = family(f, l)
        T = np.array([TUPLES[i // 64] != TUPLES[i % 64] and r.requires(TUPLES[i // 64], TUPLES[i % 64]) for i in range(4096)])
        rel = pickle.loads((P / "stage12/results/checkpoints" / f"{f}-stable-{l}-baby.pkl").read_bytes()).relations
        yes, no = np.array(sorted(rel.yes)), np.array(sorted(rel.no))
        for hull in (False, True):
            pred, n, unresolved = learn(yes, no, hull)
            pred[np.arange(64) * 65] = False
            tp = (pred & T).sum()
            out[hull].append((tp / max(1, pred.sum()), tp / T.sum(), n, unresolved, (pred == T).all()))
    for hull in (False, True):
        a = np.array(out[hull], float)
        print(f"{f:8} {'range' if hull else 'set  '} precision {a[:,0].mean():.3f} recall {a[:,1].mean():.3f} parts {a[:,2].mean():.1f} unexcluded-no {a[:,3].mean():.1f} exact {int(a[:,4].sum())}/24")
