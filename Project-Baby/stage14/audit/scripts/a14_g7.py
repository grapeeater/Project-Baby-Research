import sys, pickle, gzip, json
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P)); sys.path.insert(0, str(Path(__file__).parent))
from stage12.learner import TUPLES, pair_id
from stage13.learner import vote_each
from stage14.study import family
from a13_rerun import needed
R = P / "stage14" / "results"
n, l = "g7", 90012
rules = family(n, l); print(vars(rules))
for cond in ("stable", "change", "alternate"):
    lr = pickle.loads((R / "checkpoints" / f"{n}-{cond}-{l}-baby.pkl").read_bytes()); rel = lr.relations; print(cond, "tier", rel.tier())
    pr = {(t, u): rel.probability(t, u) for t in TUPLES for u in TUPLES if t != u}
    fb = {k for k, v in pr.items() if v > 0.5 and not rules.requires(*k)}
    print(" false beliefs", len(fb), "prob values", sorted({round(pr[k], 3) for k in fb}), "proven", len(rel.yes), "no", len(rel.no))
    if cond != "stable" or not fb: continue
    lit, tab, w = rel.broader(); print(" surviving tier-2 explanations", len(lit))
    allp = [pair_id(t, u) for t in TUPLES for u in TUPLES if t != u]; truth = np.array([rules.requires(TUPLES[p // 64], TUPLES[p % 64]) for p in allp])
    h = vote_each(lit, tab, allp); exact = (h == truth).all(1); print(" exactly-true explanations", int(exact.sum()), "weight share", float(w[exact].sum() / w.sum()) if hasattr(w, "sum") else None, "distinct extensions", len({x.tobytes() for x in h}))
    print(" false-belief examples", sorted(fb)[:6])
    d = json.load(gzip.open(R / f"{n}-{cond}-{l}-baby.json.gz", "rt"))
    eps = chances = tested = detour = 0; idxs = []
    for r in d["episodes"]:
        T = [tuple(t) for t in r["targets"]]; need = needed(rules, T, r["goals"])
        inst = [(i, j) for i in range(len(T)) for j in range(len(T)) if i != j and (T[i], T[j]) in fb]
        instn = [(i, j) for i, j in inst if i in need and j not in need]
        if not inst: continue
        eps += 1; chances += len(instn); dial = [0] * len(T); idxs.append((r["index"], len(inst), len(instn)))
        for i, c, adv in r["log"]:
            if adv:
                tested += sum(1 for a, b in inst if a == i and dial[i] == 0 and dial[b] < 2); dial[i] += 1
        detour += sum(dial[j] == 2 for j in {j for _, j in instn})
    print(" training tasks containing a finally-false-believed pair", eps, "| where target needed & other unneeded", chances, "| tested", tested, "| detours", detour, idxs)
    for p in d["probes"]:
        if not p["success"] or not p["confident"]:
            T = [tuple(t) for t in p["targets"]]
            print("  probe", p["kind"], p["index"], "ok", p["success"], "confident", p["confident"], "false-believed pairs in scene", sum((T[i], T[j]) in fb for i in range(len(T)) for j in range(len(T)) if i != j), "actions", len(p["log"]), "shortest", p["shortest"])
