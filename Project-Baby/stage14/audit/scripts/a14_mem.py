"""From saved checkpoints: wrong beliefs at the end, how much of each probe was already proven fact,
why she is unsure, and novelty of the choice rules."""
import sys, pickle, gzip, json
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage12.learner import TUPLES, pair_id
from stage14.study import family
from stage13.study import family as fam13
import stage12.study as xii
R = P / "stage14" / "results"
ALL = [f"g{i}" for i in range(1, 9)] + ["alpha", "beta", "toddler", "s2"]
for n in ALL:
    fp = []; miss = []; ed = pv = und = pairs = 0; tiers = []; unsure_fact_only = unsure = 0; allfacts = 0; nprobe = 0
    for l in range(90001, 90013):
        rules = family(n, l)
        lr = pickle.loads((R / "checkpoints" / f"{n}-stable-{l}-baby.pkl").read_bytes()); rel = lr.relations; tiers.append(rel.tier())
        f = m = 0
        for t in TUPLES:
            for u in TUPLES:
                if t != u:
                    b = rel.probability(t, u) > 0.5; r = rules.requires(t, u); f += b and not r; m += r and not b
        fp.append(int(f)); miss.append(int(m))
        d = json.load(gzip.open(R / f"{n}-stable-{l}-baby.json.gz", "rt"))
        for p in d["probes"]:
            T = [tuple(t) for t in p["targets"]]; nprobe += 1
            te = [pair_id(T[i], T[j]) for i in range(len(T)) for j in range(len(T)) if i != j and rules.requires(T[i], T[j])]
            ed += len(te); pv += sum(e in rel.yes for e in te)
            q = [pair_id(t, u) for t in T for u in T if t != u]
            u_ = sum(x not in rel.yes and x not in rel.no for x in q); und += u_; pairs += len(q); allfacts += u_ == 0
            unsure += not p["confident"]
    print(n, "tier", np.bincount(tiers, minlength=3).tolist(), "wrong beliefs (false pos) per lifetime", fp, "missed", miss,
          "| true links in probes already proven", round(pv / max(1, ed), 3), "| probe pairs unsettled by facts", round(und / pairs, 3), "| probes fully covered by facts", allfacts, "of", nprobe, "| unsure", unsure)

# choice rules: is each fresh world's ordinary choice table one an older family can produce?
def ctab(r): return tuple(r.right(False, s, a) for s in (0, 1) for a in TUPLES)
old = {}
for name, fn in [(f"f{i}", fam13) for i in range(1, 9)] + [(x, xii.family) for x in ("alpha", "beta", "toddler", "s1", "s2", "s3", "oldsealed")]:
    old[name] = {ctab(fn(name, s)) for s in range(1, 3000)}
for n in ALL[:8]:
    mine = [ctab(family(n, l)) for l in range(90001, 90013)]
    print(n, "choice tables: distinct in final", len(set(mine)), "| final seeds whose choice table an older family also produces", {o: sum(t in old[o] for t in mine) for o in old if any(t in old[o] for t in mine)})
