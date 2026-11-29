import sys, pickle, gzip, json
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage12.learner import TUPLES, library, pair_id
from stage13.study import family
R = P / "stage13" / "results"
LIB = np.unpackbits(library()[0], axis=1).astype(bool)
ALLP = np.array([i for i in range(4096) if i // 64 != i % 64])
for l in (80010, 80012, 80001):
    rules = family("alpha", l); print("\nalpha", l, "q", rules.q, "k", rules.k)
    truth = np.zeros(4096, bool); truth[ALLP] = [rules.requires(TUPLES[p // 64], TUPLES[p % 64]) for p in ALLP]
    lr = pickle.loads((R / "checkpoints" / f"alpha-stable-{l}-baby.pkl").read_bytes()); rel = lr.relations
    parts = rel.hypotheses(); w = rel.weight / rel.weight.sum()
    exts = {}
    for h, wt in zip(parts, w):
        hold = np.ones(4096, bool)
        for s in h:
            if s >= 0: hold &= LIB[s]
        k = hold.tobytes(); e = exts.setdefault(k, [hold, 0.0, 0, h]); e[1] += wt; e[2] += 1
    for hold, wt, cnt, h in exts.values():
        fp = hold & ~truth
        ex = [(TUPLES[p // 64], TUPLES[p % 64]) for p in np.flatnonzero(hold)[:4]]
        print(" extension size", int(hold.sum()), "weight", round(wt, 4), "n", cnt, "false pos", int(fp.sum()), "example literal ids", h.tolist(), ex)
    big = max(exts.values(), key=lambda e: e[0].sum())[0]; fp = big & ~truth
    # in training: how often did a false-positive pair (t,u) occur in a scene at all, and with t needed (in closure)?
    d = json.load(gzip.open(R / f"alpha-stable-{l}-baby.json.gz", "rt"))
    inscene = advopen = 0; scenes_with = 0
    for r in d["episodes"]:
        T = [tuple(t) for t in r["targets"]]
        pairs = [(i, j) for i in range(len(T)) for j in range(len(T)) if i != j and fp[pair_id(T[i], T[j])]]
        inscene += len(pairs); scenes_with += bool(pairs)
        dial = [0] * len(T)
        for i, c, adv in r["log"]:
            if adv:
                advopen += sum(1 for (a, b) in pairs if a == i and dial[b] < 2)
                dial[i] += 1
    print(" false-positive pairs present in training scenes:", inscene, "scenes", scenes_with, "| times target advanced with such an other open:", advopen)
    print(" yes facts:", [(TUPLES[p // 64], TUPLES[p % 64]) for p in sorted(rel.yes)])
    # among all 4032 ordered pairs of the false-positive type, how many can co-occur as distractor: sums
