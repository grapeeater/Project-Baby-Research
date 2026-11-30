"""Which fresh worlds can be used, and the lifetimes they form, from their rules alone.

py -3.12 -m stage18.eligibility check p1 p2     what an author may run: pass or fail only
py -3.12 -m stage18.eligibility record          all fresh worlds; writes eligibility.json

A world is eligible as in Stage XVII (interface; prerequisite, choice and lock rules expressible;
supports the lock tasks; new), where "used" now includes the Stage XVII worlds.

Lifetimes: over eligible worlds in name order w0, w1, ..., lifetime set i is
(w_i, w_i+1, w_i+2, w_i+3) taken around the circle: A, B, C and the choice donor X of D. A set is
used if, on every seed that could be run, no two of its four choice rules agree on half or more of
the choices (a changed law keeps at least half, so such worlds are not distinct to her) and D passes
the interface check. Seeds: from 98001, as many as give at least 48 lifetimes over the usable sets
and never fewer than 6 (8 sets: 6 seeds; 4 sets: 12).
"""
import hashlib
import importlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from math import ceil
from pathlib import Path

import numpy as np

from stage11.env import TUPLES, check_family
from stage16 import novelty as first
from stage16b import eligibility as xvi
from stage17 import eligibility as xvii
from stage18.run import Transfer

HERE = Path(__file__).resolve().parent
FRESH = tuple(f"p{i}" for i in range(1, 9))
SEEDS = tuple(range(98001, 98013))                  # every lifetime seed that could be run
FEWEST_SEEDS, LIFETIMES = 6, 48
CHECK_SEEDS = tuple(range(98001, 98025))
AGREE = 0.5
MIN_SETS = 4


def load(name):
    return importlib.import_module("stage18.sealed." + name).Family


def used():
    prerequisites, lock_sets = xvii.used_prerequisites(), xvii.used_lock_sets()
    for name in xvii.FRESH:
        cls = xvii.load(name)
        prerequisites = np.concatenate(
            [prerequisites, np.stack([xvi.required_pairs(cls(s)) for s in xvii.SEEDS])])
        lock_sets = np.concatenate(
            [lock_sets, np.stack([xvii.lock_pairs(cls(s)) for s in xvii.SEEDS])])
    return prerequisites, lock_sets


def check_seed(task):
    name, seed = task
    rules = load(name)(seed)
    from random import Random
    from stage17 import measure, tasks
    result = dict(
        prerequisite=xvi.prerequisite_expressible(rules),
        choices=not xvi.choices_expressible(rules),
        locks=bool(xvii.lock_pairs(rules).any())
        and xvi.prerequisite_expressible(xvii.LockOnly(rules)),
        tasks=tasks.supports(rules, Random(f"support/{name}/{seed}")))
    if result["tasks"]:
        result["tasks"] = all(
            measure.build(rules, name, seed, kind, index, set()) is not None
            for kind in measure.KINDS if not kind.startswith("free_") for index in range(3))
        result["tasks"] = result["tasks"] and tasks.training(rules, Random(seed)) is not None
    return result


def examine(name, prerequisites, lock_sets, pool):
    cls = load(name)
    problems = check_family(cls, CHECK_SEEDS)
    rows = list(pool.map(check_seed, [(name, s) for s in CHECK_SEEDS]))
    result = dict(interface=not problems,
                  **{k: all(r[k] for r in rows) for k in ("prerequisite", "choices", "locks",
                                                          "tasks")})
    mine = np.stack([xvi.required_pairs(cls(s)) for s in CHECK_SEEDS])
    mine_locks = np.stack([xvii.lock_pairs(cls(s)) for s in CHECK_SEEDS])
    closest = max(first.overlap(truth, prerequisites) for truth in mine)
    closest_lock = max(first.overlap(truth, lock_sets) for truth in mine_locks)
    result.update(new=bool(closest < first.REPEAT and closest_lock < first.REPEAT),
                  closest_overlap=round(float(closest), 2),
                  closest_lock_overlap=round(float(closest_lock), 2))
    result["eligible"] = all(result[k] for k in ("interface", "prerequisite", "choices", "locks",
                                                 "tasks", "new"))
    return result, mine, mine_locks


def agreement(a, b):
    return sum(a.right(False, s, t) == b.right(False, s, t) for s in (0, 1) for t in TUPLES) / 128


def seeds_for(sets):
    """The seeds of the registered run for this many usable sets."""
    return SEEDS[:max(FEWEST_SEEDS, ceil(LIFETIMES / sets))]


def sets_of(eligible, loader):
    """(used sets, rejected sets with the reason)."""
    good, bad = [], []
    count = len(eligible)
    if count < 4:
        return good, bad
    for i in range(count):
        names = [eligible[(i + k) % count] for k in range(4)]
        worst = max(agreement(loader(a)(s), loader(b)(s))
                    for a, b in combinations(names, 2) for s in SEEDS)

        def transfer(seed, a=names[0], x=names[3]):
            return Transfer(loader(a)(seed), loader(x)(seed))

        problems = check_family(transfer, SEEDS)
        if worst < AGREE and not problems:
            good.append(names)
        else:
            bad.append(dict(names=names, choice_agreement=round(worst, 2),
                            problems=problems[:3]))
    return good, bad


def main(argv):
    if argv[:1] not in (["check"], ["record"]):
        raise SystemExit(__doc__)
    prerequisites, lock_sets = used()
    with ProcessPoolExecutor(max_workers=8 if argv == ["record"] else 4) as pool:
        if argv[0] == "check":
            for name in argv[1:]:
                result = examine(name, prerequisites, lock_sets, pool)[0]
                del result["closest_overlap"], result["closest_lock_overlap"]
                print(name, result)
            return
        report = dict(worlds={})
        for name in FRESH:
            path = HERE / "sealed" / f"{name}.py"
            if not path.exists():
                continue
            result, mine, mine_locks = examine(name, prerequisites, lock_sets, pool)
            result["sha256"] = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            report["worlds"][name] = result
            prerequisites = np.concatenate([prerequisites, mine])
            lock_sets = np.concatenate([lock_sets, mine_locks])
    eligible = [n for n in FRESH if report["worlds"].get(n, {}).get("eligible")]
    report["sets"], report["rejected_sets"] = sets_of(eligible, load)
    (HERE / "eligibility.json").write_text(json.dumps(report, indent=1) + "\n", newline="\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
