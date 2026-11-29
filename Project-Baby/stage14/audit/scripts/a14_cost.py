"""What the change cost in adaptation: the unchanged Stage XIII learner on the final change/alternate
tasks (not run by the study), own driver, same measures as the gates."""
import sys, json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P)); sys.path.insert(0, str(Path(__file__).parent))


def one(task):
    name, cond, seed = task
    from stage12 import study as xii
    from stage13.learner import Learner as XIII
    from stage14.study import family
    from a13_rerun import drive, needed
    rules = family(name, seed); lr = XIII("baby"); rows = []
    for idx in range(180):
        sc = xii.training_scene(rules, name, seed, idx); ch = xii.changed_at(cond, idx)
        log, _ = drive(lr, rules, sc, ch, 80, False)
        nd = needed(rules, sc.targets, sc.goals); dial = {}
        for t, _, adv in log: dial[t] = dial.get(t, 0) + adv
        ok = all(dial.get(g, 0) == 2 for g in sc.goals) and len(log) <= 2 * len(nd) + 2
        aff = any(rules.right(False, s, sc.targets[i]) != rules.right(True, s, sc.targets[i]) for i in nd for s in (0, 1))
        rows.append((int(ok), int(aff), len(log)))
    return dict(name=name, cond=cond, seed=seed, rows=rows)


if __name__ == "__main__":
    names = [f"g{i}" for i in range(1, 9)] + ["alpha", "beta", "toddler", "s2"]
    tasks = [(n, c, s) for n in names for c in ("change", "alternate") for s in range(90001, 90013)]
    out = open(Path(__file__).with_name("a14_cost.jsonl"), "w")
    with ProcessPoolExecutor(max_workers=4) as pool:
        for r in pool.map(one, tasks, chunksize=1): out.write(json.dumps(r) + "\n"); out.flush()
    print("done")
