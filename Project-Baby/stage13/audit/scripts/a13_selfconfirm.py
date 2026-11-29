"""For lifetimes that ended with false beliefs: were those beliefs testable in training, and what did she do?"""
import sys, pickle, gzip, json
from pathlib import Path
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P)); sys.path.insert(0, str(Path(__file__).parent))
from stage12.learner import TUPLES
from stage13.study import family
from a13_rerun import needed
R = P / "stage13" / "results"
for n, l in [("alpha", 80010), ("alpha", 80012), ("f6", 80001), ("f6", 80002), ("f6", 80003), ("f2", 80003), ("f5", 80002)]:
    rules = family(n, l)
    lr = pickle.loads((R / "checkpoints" / f"{n}-stable-{l}-baby.pkl").read_bytes()); rel = lr.relations; rel.tier()
    fb = {(t, u) for t in TUPLES for u in TUPLES if t != u and rel.probability(t, u) > 0.5 and not rules.requires(t, u)}
    d = json.load(gzip.open(R / f"{n}-stable-{l}-baby.json.gz", "rt"))
    eps = chances = tested = detour = 0
    for r in d["episodes"]:
        T = [tuple(t) for t in r["targets"]]; need = needed(rules, T, r["goals"])
        inst = [(i, j) for i in need for j in range(len(T)) if j not in need and (T[i], T[j]) in fb]
        if not inst: continue
        eps += 1; chances += len(inst); dial = [0] * len(T)
        for i, c, adv in r["log"]:
            if adv:
                tested += sum(1 for a, b in inst if a == i and dial[i] == 0 and dial[b] < 2)
                dial[i] += 1
        detour += sum(dial[j] == 2 for j in {j for _, j in inst})
    print(n, l, "false beliefs at end", len(fb), "| training tasks where one could be tested", eps, "| chances", chances, "| tested", tested, "| unneeded targets completed instead", detour)
