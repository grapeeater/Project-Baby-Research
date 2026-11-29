"""How often does the alpha failure happen? Fresh, unregistered seeds; both learners; own driver."""
import sys
from copy import deepcopy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P)); sys.path.insert(0, str(Path(__file__).parent))

def one(task):
    seed, arm, name = task
    from stage12 import study as xii
    from stage12.learner import Learner as Previous, TUPLES
    from stage13.learner import Learner
    from stage13.study import family
    from a13_rerun import drive, needed
    rules = family(name, seed)
    lr = Previous("baby") if arm == "previous" else Learner("baby")
    seen = set()
    for idx in range(150):
        sc = xii.training_scene(rules, name, seed, idx)
        drive(lr, rules, sc, False, 80, False)
        seen.add(frozenset(sc.targets[i] for i in needed(rules, sc.targets, sc.goals)))
    lr.relations.tier() if arm != "previous" else lr.relations.hypotheses()
    ok = 0
    for kind in ("compose", "trap"):
        for i in range(20):
            c = deepcopy(lr); c.frozen = True
            sc = xii.probe_scene(rules, name, seed, kind, i, seen)
            log, _ = drive(c, rules, sc, False, 0, False)
            n = needed(rules, sc.targets, sc.goals)
            dial = {}
            for t, _, adv in log: dial[t] = dial.get(t, 0) + adv
            ok += all(dial.get(g, 0) == 2 for g in sc.goals) and len(log) <= 2 * len(n) + 2
    fp = sum(lr.relations.probability(t, u) > 0.5 and not rules.requires(t, u) for t in TUPLES for u in TUPLES if t != u)
    return seed, arm, ok, fp

if __name__ == "__main__":
    name = sys.argv[1]; lo, hi = int(sys.argv[2]), int(sys.argv[3])
    tasks = [(s, a, name) for s in range(lo, hi) for a in ("baby", "previous")]
    res = {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for s, a, ok, fp in pool.map(one, tasks, chunksize=1): res[s, a] = (ok, fp)
    for a in ("baby", "previous"):
        v = [res[s, a] for s in range(lo, hi)]
        print(name, a, "lifetimes", len(v), "below 40/40:", sum(o < 40 for o, _ in v), "with false beliefs:", sum(f > 0 for _, f in v), "mean probe success", sum(o for o, _ in v) / 40 / len(v))
        print("   failing", [(s, *res[s, a]) for s in range(lo, hi) if res[s, a][0] < 40])
