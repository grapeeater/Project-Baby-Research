"""Diagnostics (read-only): what could and could not be expressed, and whether Baby's own
evidence in s2 would have identified the rule in a wider, generic comparison language."""
import pickle, sys
from itertools import product
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage12.learner import library, TUPLES
from stage12.study import family
L = range(60001, 60025)
def truth(f, l):
    r = family(f, l)
    return np.array([TUPLES[i // 64] != TUPLES[i % 64] and r.requires(TUPLES[i // 64], TUPLES[i % 64]) for i in range(4096)])
lib = np.unpackbits(library()[0], axis=1)[:, :4096].astype(bool)
print("library literals", len(lib))
def min_width(T, lits):
    cov = lits[lits[:, T].all(1)]
    if not len(cov) or (cov.all(0) != T).any(): return None
    neg = cov[:, ~T]
    if (~neg.any(1)).any(): return 1
    m = neg.astype(np.float32)
    if ((m @ m.T) == 0).any(): return 2
    return "3+"
for f in ("alpha", "beta", "toddler", "oldsealed", "s1", "s2", "s3"):
    w = [min_width(truth(f, l), lib) for l in L]
    print(f, "expressible width per seed:", {str(k): w.count(k) for k in set(w)}, "density", round(np.mean([truth(f, l).mean() for l in L]), 3))
# ---- wider generic language: (sum of +-attributes) compared with a constant by ==, <, > ----
vals = np.array([[*TUPLES[i // 64], *TUPLES[i % 64]] for i in range(4096)], np.int16).T
coef = np.array([c for c in product((-1, 0, 1), repeat=6) if any(c)], np.int16)
sums = coef @ vals
rows, cost, seen = [], [], set()
diag = np.arange(64) * 65
for k in np.argsort((coef != 0).sum(1), kind="stable"):
    s = sums[k]
    for v in range(int(s.min()), int(s.max()) + 1):
        for t in (s == v, s < v, s > v):
            t = t.copy(); t[diag] = False
            if not t.any(): continue
            key = np.packbits(t).tobytes()
            if key not in seen:
                seen.add(key); rows.append(t); cost.append(int((coef[k] != 0).sum()))
wide = np.array(rows); wcost = np.array(cost)
print("wider literals", len(wide))
for f in ("s2",):
    w = [min_width(truth(f, l), wide) for l in L]
    print(f, "in wider language, width per seed:", {str(k): w.count(k) for k in set(w)})
res = []
for l in L:
    T = truth("s2", l)
    learner = pickle.loads((P / "stage12/results/checkpoints" / f"s2-stable-{l}-baby.pkl").read_bytes())
    rel = learner.relations
    yes = np.array(sorted(rel.yes)); no = np.array(sorted(rel.no))
    cov = np.flatnonzero(wide[:, yes].all(1))
    neg = wide[np.ix_(cov, no)]
    order = np.lexsort((neg.sum(1), wcost[cov]))[:3000]
    cov, neg = cov[order], neg[order]
    m = neg.astype(np.float32); a, b = np.nonzero(np.triu((m @ m.T) == 0, 0))
    hyp = {}
    for i, j in zip(a, b):
        t = wide[cov[i]] & wide[cov[j]]
        if all(t[sorted(g)].any() for g in rel.some):
            key = t.tobytes(); c = wcost[cov[i]] + (wcost[cov[j]] if i != j else 0)
            if key not in hyp or c < hyp[key][0]: hyp[key] = (c, t)
    hs = sorted(hyp.values(), key=lambda x: x[0])
    if not hs: res.append((l, len(yes), len(no), int(T.sum()), 0, None, None, None)); continue
    best = hs[0][1]; wts = np.array([np.exp(-float(c)) for c, _ in hs]); vote = (wts @ np.array([t for _, t in hs]).astype(float)) / wts.sum() > 0.5
    f1 = lambda p: 2 * (p & T).sum() / max(1, p.sum() + T.sum())
    res.append((l, len(yes), len(no), int(T.sum()), len(hs), any((t == T).all() for _, t in hs), round(f1(best), 3), round(f1(vote), 3)))
print("s2: lifetime, proven yes, proven no, true pairs, consistent wide hypotheses, truth among them, F1 simplest, F1 vote")
for r in res: print(r)
ok = [r for r in res if r[4]]
print("truth among survivors:", sum(bool(r[5]) for r in ok), "of", len(res), "| mean F1 simplest", np.mean([r[6] for r in ok]), "| mean F1 vote", np.mean([r[7] for r in ok]),
      "| mean yes", np.mean([r[1] for r in res]), "mean true pairs", np.mean([r[3] for r in res]))
