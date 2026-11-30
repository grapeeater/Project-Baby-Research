"""Development only (used worlds): is established knowledge protected when worlds change quickly or
cannot be told apart? Established knowledge and hypotheses are counted separately.

py -3.12 -m stage18b.dev_protect <old|new> [seeds] [first seed] [schedules,...]

A stored fact is false here if no single visited world accounts for it, memory by memory.
Lifetimes ("sets") are the eight development sets and the four rotations of p5-p8, all used.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from stage18 import eligibility
from stage18.dev_locks import SETS, distinct, worlds_for
from stage18.run import (Truth, false_in, memories, probe, probe_scenes, scene_for, train)
from stage18.stress import Twin
from stage18.study import worlds_for as sealed_worlds_for

HERE = Path(__file__).resolve().parent
PSETS = tuple(tuple(f"p{5 + (i + k) % 4}" for k in range(4)) for i in range(4))
ALL = tuple(SETS) + PSETS


def worlds_of(k, seed):
    """[A, B, C, A's twin] and their names, or None if the set is not usable on this seed."""
    names = ALL[k]
    if names[0].startswith("p"):
        four = sealed_worlds_for("sealed", names, seed)
    else:
        if not distinct(names, seed):
            return None
        four = worlds_for(names, seed)
    worlds = list(four[:3]) + [Twin(four[0], four[1])]
    labels = list(names[:3]) + [f"{names[0]}|{names[1]}"]
    return worlds, labels


def cycle(length, rounds):
    return [(w, length) for _ in range(rounds) for w in (0, 1, 2)]


def schedule(kind):
    """(world, tasks, probe all worlds visited so far after this visit?)"""
    if kind in ("cycle6", "cycle12"):
        length = int(kind[5:])
        visits = [(w, n, False) for w, n in cycle(length, 96 // length)]
    elif kind == "protect":       # learn the three worlds properly, then switch fast
        visits = [(0, 90, False), (1, 90, False), (2, 90, True)]
        visits += [(w, n, False) for w, n in cycle(6, 4) + cycle(12, 2) + cycle(3, 4)]
        visits[-1] = (visits[-1][0], visits[-1][1], True)
    elif kind == "twin":
        visits = [(0, 90, True), (3, 60, False), (0, 60, True), (3, 60, False), (0, 30, True)]
    else:
        raise ValueError(kind)
    return visits


def learner_of(which):
    if which == "old":
        from stage18.learner import Persisting
        return Persisting("baby")
    from stage18b.learner import Verified
    return Verified("baby")


def established_and_hypotheses(learner):
    """(memories holding established knowledge, memories holding anything she acts on)."""
    if hasattr(learner, "established"):
        return learner.established(), learner.hypotheses()
    return memories(learner)


def count(truths, held):
    return sum(min(false_in(t, m) for t in truths) for m in held)


def size(held):
    """Stored facts: proven prerequisite and lock pairs (either way) and verified choices."""
    return sum(len(m["relations"].yes) + len(m["relations"].no) + len(m["locking"].yes)
               + len(m["locking"].no) + sum(len(c.own) for c in m["contexts"]) for m in held)


def run(task):
    which, k, seed, kind = task
    made = worlds_of(k, seed)
    if made is None:
        return None
    worlds, labels = made
    truths = [Truth(rules) for rules in worlds]
    learner = learner_of(which)
    seen = [set() for _ in worlds]
    visited, probes, exams = [], {}, []
    trace = dict(established=[], hypotheses=[], size=[], success=[], actions=[], failed=[],
                 world=[])
    for number, (w, tasks, look) in enumerate(schedule(kind)):
        if w not in visited:
            visited.append(w)
        for index in range(tasks):
            row = train(learner, worlds[w], scene_for(worlds[w], labels[w], seed,
                                                      f"{kind}{number}", index), seen[w])
            held, working = established_and_hypotheses(learner)
            known = [truths[i] for i in visited]
            trace["established"].append(count(known, held))
            trace["hypotheses"].append(count(known, working))
            trace["size"].append(size(held))
            trace["success"].append(int(row["success"]))
            trace["actions"].append(len(row["log"]))
            trace["failed"].append(sum(not a for _, _, a in row["log"]))
            trace["world"].append(w)
        if w not in probes:
            probes[w] = probe_scenes(worlds[w], labels[w], seed, seen[w])
        if look:
            exams.append(dict(after=number, shares={
                v: probe(learner, worlds[v], probes[v])[0] for v in sorted(probes)}))
    return dict(which=which, set=k, seed=seed, kind=kind, trace=trace, exams=exams,
                memories=len(learner.worlds))


def report(rows):
    for kind in dict.fromkeys(r["kind"] for r in rows):
        mine = [r for r in rows if r["kind"] == kind]
        tasks = sum(len(r["trace"]["success"]) for r in mine)

        def share(key):
            return sum(x > 0 for r in mine for x in r["trace"][key]) / tasks

        def per_task(key, clean):
            picked = [v for r in mine for v, h in zip(r["trace"][key], r["trace"]["hypotheses"])
                      if (h == 0) == clean]
            return sum(picked) / len(picked) if picked else float("nan")

        print(f"{kind}: {len(mine)} lifetimes")
        print(f"  established: lifetimes ever false {sum(max(r['trace']['established']) > 0 for r in mine)},"
              f" ending false {sum(r['trace']['established'][-1] > 0 for r in mine)},"
              f" most {max(max(r['trace']['established']) for r in mine)},"
              f" facts held at end (mean) {sum(r['trace']['size'][-1] for r in mine) / len(mine):.0f}")
        print(f"  hypotheses false: share of tasks {share('hypotheses'):.1%},"
              f" most {max(max(r['trace']['hypotheses']) for r in mine)}")
        for name, key in (("success", "success"), ("failed actions", "failed")):
            print(f"  {name} per task: with no false hypothesis {per_task(key, True):.3f},"
                  f" with some {per_task(key, False):.3f}")
        print(f"  success all {sum(sum(r['trace']['success']) for r in mine) / tasks:.1%},"
              f" memories at end {sorted(r['memories'] for r in mine)}")
        for i in range(len(mine[0]["exams"])):
            worlds = mine[0]["exams"][i]["shares"]
            print("  probes after visit", mine[0]["exams"][i]["after"], {
                w: round(sum(r["exams"][i]["shares"][w] for r in mine) / len(mine), 3)
                for w in worlds})


def main(argv):
    which = argv[0]
    seeds = int(argv[1]) if len(argv) > 1 else 1
    first = int(argv[2]) if len(argv) > 2 else 77001
    kinds = argv[3].split(",") if len(argv) > 3 else ("cycle6", "cycle12", "protect", "twin")
    work = [(which, k, seed, kind) for kind, k, seed
            in product(kinds, range(len(ALL)), range(first, first + seeds))]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = [r for r in pool.map(run, work, chunksize=1) if r]
    (HERE / "dev").mkdir(exist_ok=True)
    stamp = 1
    while (HERE / "dev" / f"protect-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"protect-{stamp}.json").write_text(json.dumps(rows))
    print("raw", f"dev/protect-{stamp}.json", "learner", which)
    report(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
