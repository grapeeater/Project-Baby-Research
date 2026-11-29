import sys, pickle
from pathlib import Path
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage12.learner import TUPLES
from stage14.study import family
R = P / "stage14" / "results" / "checkpoints"
for n in ["g1", "g2", "g3", "g7", "g8", "alpha", "beta", "toddler", "s2"]:
    for c in ("stable", "change", "alternate"):
        bad = []
        for l in range(90001, 90013):
            rules = family(n, l); rel = pickle.loads((R / f"{n}-{c}-{l}-baby.pkl").read_bytes()).relations; rel.tier()
            fp = sum(rel.probability(t, u) > 0.5 and not rules.requires(t, u) for t in TUPLES for u in TUPLES if t != u)
            ms = sum(rel.probability(t, u) <= 0.5 and rules.requires(t, u) for t in TUPLES for u in TUPLES if t != u)
            if fp or ms: bad.append((l, int(fp), int(ms)))
        print(n, c, "lifetimes ending with wrong beliefs:", bad)
