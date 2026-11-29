"""Independent reachability for g1-g8 and a novelty check: is each fresh prerequisite relation identical,
as a set of ordered pairs, to one an older family can produce?"""
import sys, json, importlib
from itertools import product
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage14.study import family
from stage13.study import family as fam13
TUP = list(product(range(4), repeat=3))
V = np.array([[*TUP[i // 64], *TUP[i % 64]] for i in range(4096)]).T
OFF = np.array([i // 64 != i % 64 for i in range(4096)])
C = np.array([c for c in product((-1, 0, 1), repeat=6) if any(c)])
SUMS = C @ V
lits = [V[k] > V[k + 3] for k in range(3)] + [V[k] < V[k + 3] for k in range(3)]
differ = sum((V[k] != V[k + 3]).astype(int) for k in range(3)); lits += [differ == n for n in (1, 2, 3)]
for row in SUMS:
    lits += [row == v for v in range(row.min(), row.max() + 1)] + [row % 4 == v for v in range(4)]
T1 = np.unique(np.array(lits) & OFF, axis=0); T1 = T1[T1.any(1)]
HALF = np.array([c for c in C if c[np.flatnonzero(c)[0]] > 0]); TERMS = HALF @ V
S = json.load(open(P / "stage14" / "results" / "summary.json"))["reachability"]


def table(r): return np.array([t != u and r.requires(t, u) for t in TUP for u in TUP])


def check(truth):
    yes = np.flatnonzero(truth); no = np.flatnonzero(~truth & OFF)
    cov = T1[T1[:, yes].all(1)]; w = cov[:, no]
    one = bool((~w.any(1)).any()); m = w.astype(np.float32); two = one or bool(((m @ m.T) == 0).any())
    anyw = bool(len(cov)) and not w.all(0).any()
    look = False
    for a in range(3):
        for b in range(3):
            cell = V[a] * 4 + V[b + 3]
            g = np.zeros(16, bool); bd = np.zeros(16, bool); g[cell[yes]] = True; bd[cell[no]] = True
            look |= not (g & bd).any()
    acc = np.zeros((len(TERMS), 37), bool); acc[np.arange(len(TERMS))[:, None], TERMS[:, yes] + 18] = True
    hold = np.take_along_axis(acc, TERMS[:, no] + 18, axis=1).astype(np.float32)
    t2one = bool((hold.sum(1) == 0).any()); t2 = t2one or bool(((hold @ hold.T) == 0).any())
    return dict(prev=two or look, cur=two or look or t2, one=one, two=two, look=look, t1_anywidth=anyw, t2one=t2one, t2=t2, t2_anywidth=not hold.all(0).any(), density=round(len(yes) / 4032, 4))


L = range(90001, 90013); mism = 0
NAMES = [f"g{i}" for i in range(1, 9)] + ["s2", "alpha", "beta", "toddler"]
for n in NAMES:
    rows = [check(table(family(n, l))) for l in L]
    for l, x in zip(L, rows):
        rec = S[f"{n}/{l}"]; mism += (rec["previous"], rec["current"]) != (x["prev"], x["cur"])
    print(n, {k: sum(x[k] for x in rows) for k in ("prev", "cur", "one", "two", "look", "t1_anywidth", "t2one", "t2", "t2_anywidth")}, "density", min(x["density"] for x in rows), max(x["density"] for x in rows))
print("disagreements with recorded reachability", mism)

# novelty: all relations older families can generate (seeds 1..3000 cover their small parameter spaces)
old = {}
import stage12.study as xii
OLD = [(f"f{i}", fam13) for i in range(1, 9)] + [(n, xii.family) for n in ("alpha", "beta", "toddler", "s1", "s2", "s3", "oldsealed")]
for name, fn in OLD:
    tabs = set()
    for s in range(1, 1500):
        try: tabs.add(table(fn(name, s)).tobytes())
        except Exception as e: print("skip", name, e); break
    old[name] = tabs; print("older family", name, "distinct relations", len(tabs))
for n in NAMES[:8]:
    tabs = [table(family(n, l)).tobytes() for l in L]
    more = {table(family(n, s)).tobytes() for s in range(1, 1500)}
    hit = {o: sum(t in old[o] for t in tabs) for o in old}
    print(n, "distinct relations (final 12 / 1500 seeds)", len(set(tabs)), len(more), "| final seeds identical to an older family's relation:", {o: h for o, h in hit.items() if h},
          "| share of its 1500-seed relations an older family produces", {o: round(len(more & old[o]) / len(more), 2) for o in old if more & old[o]})
