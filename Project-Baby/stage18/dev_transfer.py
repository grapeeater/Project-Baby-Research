"""Development only: where the transfer saving in lock worlds is lost.

py -3.12 -m stage18.dev_transfer states <dir> [seeds]   train A, B, C, A once; save each learner
py -3.12 -m stage18.dev_transfer curves <dir>           D curves from the saved learners:

  mine     the learner as she arrives (code as it is now)
  new      a learner new to everything (what the target compares with)
  facts    a one-memory learner handed what was stored about A's prerequisites and locks when
           A was first left
  all      the same with what A's memory holds when D begins (two visits to A)
  truth    a one-memory learner handed the true prerequisite and lock rule for every pair: no
           carrying over of A's prerequisites and locks can do better than this
"""
import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
from pathlib import Path
from random import Random

from stage17.devlocks import locked
from stage17.learner import Planning
from stage18.dev_locks import SETS, distinct, worlds_for
from stage18.eligibility import AGREE, agreement
from stage18.learner import Persisting
from stage18.measure import transfer
from stage18.run import (ORDER, TRANSFER, VISIT, Transfer, Truth, probe, probe_scenes,
                         scene_for, train)

HERE = Path(__file__).resolve().parent


def drawn(count):
    """Four-world lifetimes drawn from the used worlds, all eligible: [(names, seed)]."""
    rng = Random("xviii-wide")
    out = []
    while len(out) < count:
        names = tuple(rng.sample(NAMES, 4))
        seed = 76001 + len(out)
        if all(locked(n, 72001 + (seed % 2)) for n in names) and distinct(names, seed):
            out.append((names, seed))
    return out


def state(task):
    directory, k, seed = task
    names = SETS[k] if isinstance(k, int) else k
    worlds = worlds_for(names, seed)
    labels = list(names[:3]) + [f"{names[0]}+{names[3]}"]
    learner = Persisting("baby")
    seen = [set() for _ in worlds]
    after_a = None
    for visit, w in enumerate(ORDER[:4]):
        for index in range(VISIT):
            train(learner, worlds[w], scene_for(worlds[w], labels[w], seed, visit, index), seen[w])
        if visit == 0:
            after_a = deepcopy((learner.relations, learner.locking))
    label = k if isinstance(k, int) else "+".join(k)
    Path(directory, f"{label}-{seed}.pkl").write_bytes(pickle.dumps((learner, seen, after_a)))


def curve(learner, worlds, labels, seed, seen):
    scenes = probe_scenes(worlds[3], labels[3], seed, seen)
    out = [probe(learner, worlds[3], scenes)]
    for index in range(TRANSFER):
        train(learner, worlds[3], scene_for(worlds[3], labels[3], seed, "curve", index), seen)
        out.append(probe(learner, worlds[3], scenes))
    return out


def curves(task):
    path, arms = task
    label, seed = Path(path).stem.rsplit("-", 1)
    seed = int(seed)
    names = SETS[int(label)] if label.isdigit() else tuple(label.split("+"))
    worlds = worlds_for(names, seed)
    labels = list(names[:3]) + [f"{names[0]}+{names[3]}"]
    learner, seen, (relations, locking) = pickle.loads(Path(path).read_bytes())
    out = {}
    for arm in arms:
        if arm == "mine":
            who = deepcopy(learner)
        else:
            who = Persisting("baby")
            if arm in ("facts", "all", "truth"):
                who = Planning("baby")
                if arm == "facts":
                    who.relations, who.locking = deepcopy(relations), deepcopy(locking)
                else:
                    a = learner.worlds[0]
                    who.relations, who.locking = deepcopy((a["relations"], a["locking"]))
                if arm == "truth":
                    truth = Truth(worlds[3])
                    for kind, real in ((who.relations, truth.relations),
                                       (who.locking, truth.locking)):
                        kind.__init__()
                        kind.yes = set(real)
                        kind.no = {p for p in range(4096) if p % 65 and p not in real}
        out[arm] = curve(who, worlds, labels, seed, set(seen[3]))
    return out


NAMES = ("alpha", "beta", "g1", "g7", "g8", "k1", "k2", "k3", "k4", "k5", "k6", "k8", "s1",
         "s2", "f6", "f7")


def knowing(rules):
    """A one-memory learner that holds the true prerequisite and lock rule for every pair."""
    who = Planning("baby")
    truth = Truth(rules)
    for kind, real in ((who.relations, truth.relations), (who.locking, truth.locking)):
        kind.yes = set(real)
        kind.no = {p for p in range(4096) if p % 65 and p not in real}
    return who


def ceiling_curve(task):
    """new against truth in one D world (A's prerequisites and locks, X's choices)."""
    a, x, seed = task
    first = locked(a, 72001 + (seed % 2))
    rules = Transfer(first, locked(x, 72001 + (seed % 2)))
    worlds, labels = [None] * 3 + [rules], [None] * 3 + [f"{a}+{x}"]
    return {arm: curve(who, worlds, labels, seed, set())
            for arm, who in (("new", Persisting("baby")), ("truth", knowing(rules)))}


def ceiling(count, out):
    """The most that carrying prerequisites and locks into D could save, over many D worlds."""
    rng = Random("xviii-ceiling")
    tasks_ = []
    while len(tasks_) < count:
        a, x = rng.sample(NAMES, 2)
        seed = 75001 + len(tasks_)
        made = [locked(n, 72001 + (seed % 2)) for n in (a, x)]
        if all(made) and agreement(*made) < AGREE:
            tasks_.append((a, x, seed))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(ceiling_curve, tasks_))
    out.write_text(json.dumps(dict(tasks=tasks_, curves=rows)))
    records = {arm: [dict(visits=[None] * 4 + [dict(curve=[c[0] for c in r[arm]])]) for r in rows]
               for arm in ("new", "truth")}
    result = transfer(records["truth"], records["new"])
    print("lifetimes", len(rows), "| tasks to 90%: handed the true rules", result["tasks"],
          "new learner", result["tasks_new_learner"], "| saved", round(result["saved"], 3),
          "95% lower bound", round(result["saved_low"], 3))
    for name in ("curve", "curve_new_learner"):
        print(f"{name:18}", " ".join(f"{v * 100:.0f}" for v in result[name][:17]))


def main(argv):
    if argv[0] == "ceiling":
        stamp = 1
        while (HERE / "dev" / f"ceiling-{stamp}.json").exists():
            stamp += 1
        ceiling(int(argv[1]), HERE / "dev" / f"ceiling-{stamp}.json")
        return
    mode, directory = argv[0], Path(argv[1])
    directory.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=8) as pool:
        if mode in ("states", "wide"):
            count = int(argv[2]) if len(argv) > 2 else 3
            if mode == "wide":
                work = [(str(directory), names, seed) for names, seed in drawn(count)]
            else:
                work = [(str(directory), k, seed)
                        for k, seed in product(range(len(SETS)), range(74001, 74001 + count))
                        if distinct(SETS[k], seed)]
            list(pool.map(state, work))
            print("saved", len(work))
            return
        arms = tuple(argv[2].split(",")) if len(argv) > 2 else ("mine", "new", "facts")
        paths = sorted(map(str, directory.glob("*.pkl")))
        rows = list(pool.map(curves, [(p, arms) for p in paths]))
    Path(directory, "curves.json").write_text(json.dumps(
        {Path(p).stem: r for p, r in zip(paths, rows)}))
    for arm in arms:
        pooled = [sum(r[arm][k][0] for r in rows) / len(rows) for k in range(TRANSFER + 1)]
        reach = next((k for k, v in enumerate(pooled) if v >= 0.9 - 1e-9), None)
        print(f"{arm:6} reaches 90% at {reach}  ", " ".join(f"{v * 100:.0f}" for v in pooled[:21]))
    records = {arm: [dict(visits=[None] * 4 + [dict(curve=[c[0] for c in r[arm]])]) for r in rows]
               for arm in arms}
    for arm in arms:
        if arm != "new" and "new" in arms:
            result = transfer(records[arm], records["new"])
            print(f"{arm} against new: saved {result['saved']:.3f}, "
                  f"95% lower bound {result['saved_low']:.3f}")


if __name__ == "__main__":
    main(sys.argv[1:])
