"""Alpha H5 failure: what she believed at the end of each stable lifetime, and why."""
import sys, pickle, gzip, json
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage12.learner import TUPLES, library, column, pair_id
from stage13.study import family
R = P / "stage13" / "results"
ALLP = [i for i in range(4096) if i // 64 != i % 64]
LIB = np.unpackbits(library()[0], axis=1).astype(bool)
for n in sys.argv[1:] or ["alpha"]:
    for l in range(80001, 80013):
        rules = family(n, l)
        truth = np.array([rules.requires(TUPLES[p // 64], TUPLES[p % 64]) for p in ALLP])
        lr = pickle.loads((R / "checkpoints" / f"{n}-stable-{l}-baby.pkl").read_bytes())
        rel = lr.relations
        tier = rel.tier()
        prob = np.array([rel.probability(TUPLES[p // 64], TUPLES[p % 64]) for p in ALLP])
        bel = prob > 0.5
        parts = rel.hypotheses()
        line = dict(tier=tier, yes=len(rel.yes), no=len(rel.no), some=len(rel.some), hyps=len(parts), lookups=len(rel.lookups()) if rel.yes else 0,
                    false_pos=int((bel & ~truth).sum()), missed=int((~bel & truth).sum()), true_pairs=int(truth.sum()))
        if len(parts):
            # is the exact true rule among the surviving conjunctions, and what share of weight does it have?
            tt = np.zeros(4096, bool); tt[ALLP] = truth
            holds = np.ones((len(parts), 4096), bool)
            for s in range(3):
                u = parts[:, s] >= 0; holds[u] &= LIB[parts[u, s]]
            exact = (holds == tt).all(1)
            line.update(exact=int(exact.sum()), exact_weight=round(float(rel.weight[exact].sum() / rel.weight.sum()), 4),
                        top_weight_exact=bool(exact[np.argmax(rel.weight)]),
                        distinct_extensions=len({h.tobytes() for h in holds}))
            # how many unproven pairs would, if tested, split the surviving explanations
            line["widths"] = np.bincount((parts >= 0).sum(1), minlength=4).tolist()
        d = json.load(gzip.open(R / f"{n}-stable-{l}-baby.json.gz", "rt"))
        line["probes_ok"] = sum(p["success"] for p in d["probes"])
        print(n, l, line)
