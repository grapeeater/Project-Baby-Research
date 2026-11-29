import sys, pickle, gzip, json
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage11.env import Scene
from stage13.learner import Learner as XIII
from stage14.study import family
R = P / "stage14" / "results"
good = ["g1", "g2", "g3", "g7", "g8"]; fam = ["alpha", "beta", "toddler"]; un = ["g4", "g5", "g6"]
rows = []
for n in good + fam + un + ["s2"]:
    for l in range(90001, 90013):
        d = json.load(gzip.open(R / f"{n}-stable-{l}-baby.json.gz", "rt"))
        lr = pickle.loads((R / "checkpoints" / f"{n}-stable-{l}-baby.pkl").read_bytes()); lr.frozen = True
        ctx = lr.contexts[lr.current]; rel = lr.relations
        for p in d["probes"]:
            T = tuple(tuple(t) for t in p["targets"]); sc = Scene(T, tuple(p["goals"]))
            new = lr.confident(sc); assert new == p["confident"]
            old = XIII.confident(lr, sc)
            need, stack = set(sc.goals), list(sc.goals)
            while stack:
                i = stack.pop()
                for j in range(len(T)):
                    if j not in need and j != i and rel.probability(T[i], T[j]) > 0.5: need.add(j); stack.append(j)
            shown = all((lambda m: m != 15 and not m & (m - 1))(ctx.own.get((s, T[i]), 15)) for i in need for s in (0, 1))
            rows.append(dict(n=n, l=l, ok=p["success"], new=new, old=old, strictest=new and shown))
def rep(g, k):
    ev = [r for r in rows if r["n"] in g]; s = [r for r in ev if r[k]]
    return dict(confident=round(len(s) / len(ev), 4), right=round(float(np.mean([r["ok"] for r in s])), 4) if s else None, wrong_sure=sum(not r["ok"] for r in s))
for k in ("new", "old", "strictest"):
    print(k, "H6", rep(good + fam, k), "H7", rep(un, k), {n: rep([n], k)["confident"] for n in good + fam + un + ["s2"]})
