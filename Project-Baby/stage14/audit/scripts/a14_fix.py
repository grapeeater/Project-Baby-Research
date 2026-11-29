"""Is the Stage XIII defect fixed? Both learners, same seeds, own driver. Used failing lifetimes first,
then unregistered seeds (990001+) on f6, alpha and the reachable/familiar worlds."""
import sys, json
from copy import deepcopy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P)); sys.path.insert(0, str(Path(__file__).parent))


def fam(name, seed):
    if name[0] == "g":
        from stage14.study import family
    elif name[0] == "f":
        from stage13.study import family
    else:
        from stage12.study import family
    return family(name, seed)


def one(task):
    name, seed, arm = task
    from stage12 import study as xii
    from stage12.learner import TUPLES
    from stage13.learner import Learner as XIII
    from stage14.learner import Testing
    from a13_rerun import drive, needed, facts_bad
    rules = fam(name, seed)
    lr = XIII("baby") if arm == "xiii" else Testing("baby")
    seen = set(); train_ok = fails = acts = 0; ever = 0
    for idx in range(150):
        sc = xii.training_scene(rules, name, seed, idx)
        log, bad = drive(lr, rules, sc, False, 80, True); ever += bad + facts_bad(rules, lr.relations)
        nd = needed(rules, sc.targets, sc.goals)
        dial = {}
        for t, _, adv in log: dial[t] = dial.get(t, 0) + adv
        train_ok += all(dial.get(g, 0) == 2 for g in sc.goals) and len(log) <= 2 * len(nd) + 2
        acts += len(log); fails += sum(1 - a for _, _, a in log)
        seen.add(frozenset(sc.targets[i] for i in nd))
    tier = lr.relations.tier()
    ok = sure = sure_wrong = 0
    for kind in ("compose", "trap"):
        for i in range(20):
            c = deepcopy(lr); c.frozen = True
            sc = xii.probe_scene(rules, name, seed, kind, i, seen)
            conf = c.confident(sc)
            log, _ = drive(c, rules, sc, False, 0, False)
            n = needed(rules, sc.targets, sc.goals)
            dial = {}
            for t, _, adv in log: dial[t] = dial.get(t, 0) + adv
            good = all(dial.get(g, 0) == 2 for g in sc.goals) and len(log) <= 2 * len(n) + 2
            ok += good; sure += conf; sure_wrong += conf and not good
    fp = miss = 0
    for t in TUPLES:
        for u in TUPLES:
            if t != u:
                b = lr.relations.probability(t, u) > 0.5; r = rules.requires(t, u); fp += b and not r; miss += r and not b
    return dict(name=name, seed=seed, arm=arm, ok=int(ok), fp=int(fp), miss=int(miss), tier=int(tier), sure=int(sure), sure_wrong=int(sure_wrong),
                train_ok=int(train_ok), fails=int(fails), acts=int(acts), false_stored=int(ever), proven=len(lr.relations.yes))


if __name__ == "__main__":
    which = sys.argv[1]
    if which == "used":
        tasks = [(n, s, a) for n, s in (("alpha", 80010), ("alpha", 80012), ("f6", 80001), ("f6", 80002)) for a in ("xiii", "xiv")]
    else:
        name, lo, hi = which, int(sys.argv[2]), int(sys.argv[3])
        tasks = [(name, s, a) for s in range(lo, hi) for a in ("xiii", "xiv")]
    out = open(Path(__file__).with_name(f"a14_fix_{which}.jsonl"), "a")
    with ProcessPoolExecutor(max_workers=int(sys.argv[4]) if len(sys.argv) > 4 else 4) as pool:
        for r in pool.map(one, tasks, chunksize=1):
            out.write(json.dumps(r) + "\n"); out.flush()
            if which == "used": print(r, flush=True)
