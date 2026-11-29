"""Independent reachability: own enumeration of both languages over all 4,096 pairs."""
import sys, json
from itertools import product
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage13.study import family
TUP = list(product(range(4), repeat=3))
V = np.array([[*TUP[i // 64], *TUP[i % 64]] for i in range(4096)]).T          # 6 x 4096
OFF = np.array([i // 64 != i % 64 for i in range(4096)])
C = np.array([c for c in product((-1, 0, 1), repeat=6) if any(c)])
SUMS = C @ V                                                                     # 728 x 4096
# tier 1 literals, rebuilt here from the Stage XII description
lits = [V[k] > V[k + 3] for k in range(3)] + [V[k] < V[k + 3] for k in range(3)]
differ = sum((V[k] != V[k + 3]).astype(int) for k in range(3)); lits += [differ == n for n in (1, 2, 3)]
for row in SUMS:
    lits += [row == v for v in range(row.min(), row.max() + 1)] + [row % 4 == v for v in range(4)]
T1 = np.unique(np.array(lits) & OFF, axis=0); T1 = T1[T1.any(1)]
print("tier-1 literals", len(T1))
HALF = np.array([c for c in C if c[np.flatnonzero(c)[0]] > 0]); TERMS = HALF @ V  # 364 x 4096
S = json.load(open(P / "stage13" / "results" / "summary.json"))["reachability"]


def check(n, l):
    r = family(n, l)
    truth = np.array([t != u and r.requires(t, u) for t in TUP for u in TUP])
    yes = np.flatnonzero(truth); no = np.flatnonzero(~truth & OFF)
    cov = T1[T1[:, yes].all(1)]; w = cov[:, no]
    one = bool((~w.any(1)).any())
    m = w.astype(np.float32); two = one or bool(((m @ m.T) == 0).any())
    anyw = bool(len(cov)) and not w.all(0).any()                               # conjunction of every covering literal
    look = False
    for a in range(3):
        for b in range(3):
            cell = V[a] * 4 + V[b + 3]
            g = np.zeros(16, bool); bd = np.zeros(16, bool); g[cell[yes]] = True; bd[cell[no]] = True
            look |= not (g & bd).any()
    # tier 2, exhaustive: tightest value set per term; one or two terms
    acc = np.zeros((len(TERMS), 37), bool); acc[np.arange(len(TERMS))[:, None], TERMS[:, yes] + 18] = True
    hold = np.take_along_axis(acc, TERMS[:, no] + 18, axis=1).astype(np.float32)   # literal true on a negative
    t2 = bool((hold.sum(1) == 0).any()) or bool(((hold @ hold.T) == 0).any())
    t2any = not hold.all(0).any()                                               # any number of value-set literals
    return dict(prev=two or look, cur=two or look or t2, one=one, two=two, look=look, t1_anywidth=anyw, t2=t2, t2_anywidth=t2any, density=round(len(yes) / 4032, 3))


L = range(80001, 80013); mism = 0
for n in [f"f{i}" for i in range(1, 9)] + ["s2", "alpha", "beta", "toddler"]:
    rows = [check(n, l) for l in L]
    for l, x in zip(L, rows):
        rec = S[f"{n}/{l}"]; mism += (rec["previous"], rec["current"]) != (x["prev"], x["cur"])
    print(n, {k: sum(x[k] for x in rows) for k in ("prev", "cur", "one", "two", "look", "t1_anywidth", "t2", "t2_anywidth")}, "density", min(x["density"] for x in rows), max(x["density"] for x in rows))
print("disagreements with recorded reachability", mism)
