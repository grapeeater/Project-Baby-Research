"""Which fresh worlds can be judged, decided from their rules alone. Nothing here runs a learner.

py -3.12 -m stage17.eligibility check m1 m2     what an author may run: pass or fail only
py -3.12 -m stage17.eligibility record          all fresh worlds; writes eligibility.json

On every final seed: the Stage XI interface holds; the prerequisite relation, every correct choice
and the lock relation are each expressible by the learner's forms; the world supports every task
(tasks.supports) and each task can be built. A world is new if no seed's prerequisite relation, and
no seed's lock relation, shares REPEAT or more (shared / either) with any used one.
"""
import hashlib
import importlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random

import numpy as np

from stage11.env import TUPLES, check_family
from stage16 import novelty as first
from stage16b import eligibility as xvi
from stage16b import novelty as second
from stage17 import measure, tasks
from stage17.devlocks import locked as development
from stage17.explore import WORLDS
from stage17.world import locks

HERE = Path(__file__).resolve().parent
FRESH = tuple(f"m{i}" for i in range(1, 9))
SEEDS = tuple(range(97001, 97025))
DEVELOPMENT_SEEDS = (72001, 72002) + tuple(range(72101, 72109))
REPEAT = first.REPEAT
LOCK_CACHE = HERE / "used_locks.npy"
BUILD_EACH = 3


def load(name):
    return importlib.import_module("stage17.sealed." + name).Family


class LockOnly:
    def __init__(self, rules):
        self.rules = rules

    def requires(self, target, other):
        return locks(self.rules, target, other)


def lock_pairs(rules):
    return xvi.required_pairs(LockOnly(rules))


def used_prerequisites():
    pool = second.used_sets()
    old = [second.sets_of(f"k{i}") for i in range(1, 9)]        # the Stage XVI worlds are now used
    return np.concatenate([pool, *old])


def used_lock_sets():
    if LOCK_CACHE.exists():
        return np.unpackbits(np.load(LOCK_CACHE), axis=1).astype(bool)
    sets = [lock_pairs(development(name, seed)) for name in WORLDS for seed in DEVELOPMENT_SEEDS
            if development(name, seed) is not None]
    stacked = np.stack(sets)
    np.save(LOCK_CACHE, np.packbits(stacked, axis=1))
    return stacked


def check_seed(task):
    name, seed = task
    rules = load(name)(seed)
    result = dict(
        prerequisite=xvi.prerequisite_expressible(rules),
        choices=not xvi.choices_expressible(rules),
        locks=bool(lock_pairs(rules).any()) and xvi.prerequisite_expressible(LockOnly(rules)),
        tasks=tasks.supports(rules, Random(f"support/{name}/{seed}")))
    if result["tasks"]:
        result["tasks"] = all(
            measure.build(rules, name, seed, kind, index, set()) is not None
            for kind in measure.KINDS if not kind.startswith("free_")
            for index in range(BUILD_EACH))
        result["tasks"] = result["tasks"] and tasks.training(rules, Random(seed)) is not None
    return result


def examine(name, prerequisites, lock_sets, pool):
    cls = load(name)
    problems = check_family(cls, SEEDS)
    rows = list(pool.map(check_seed, [(name, s) for s in SEEDS]))
    result = dict(interface=not problems,
                  **{k: all(r[k] for r in rows) for k in ("prerequisite", "choices", "locks",
                                                          "tasks")})
    mine = np.stack([xvi.required_pairs(cls(s)) for s in SEEDS])
    mine_locks = np.stack([lock_pairs(cls(s)) for s in SEEDS])
    closest = max(first.overlap(truth, prerequisites) for truth in mine)
    closest_lock = max(first.overlap(truth, lock_sets) for truth in mine_locks)
    result.update(new=bool(closest < REPEAT and closest_lock < REPEAT),
                  closest_overlap=round(float(closest), 2),
                  closest_lock_overlap=round(float(closest_lock), 2))
    result["eligible"] = all(result[k] for k in ("interface", "prerequisite", "choices", "locks",
                                                 "tasks", "new"))
    return result, mine, mine_locks


def main(argv):
    if argv[:1] not in (["check"], ["record"]):
        raise SystemExit(__doc__)
    prerequisites, lock_sets = used_prerequisites(), used_lock_sets()
    with ProcessPoolExecutor(max_workers=8 if argv == ["record"] else 4) as pool:
        if argv[0] == "check":
            for name in argv[1:]:
                result = examine(name, prerequisites, lock_sets, pool)[0]
                del result["closest_overlap"], result["closest_lock_overlap"]
                print(name, result)
            return
        report = dict(used_rule_sets=len(prerequisites), used_lock_sets=len(lock_sets), worlds={})
        for name in FRESH:
            path = HERE / "sealed" / f"{name}.py"
            if not path.exists():
                continue
            result, mine, mine_locks = examine(name, prerequisites, lock_sets, pool)
            result["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            report["worlds"][name] = result
            prerequisites = np.concatenate([prerequisites, mine])
            lock_sets = np.concatenate([lock_sets, mine_locks])
    (HERE / "eligibility.json").write_text(json.dumps(report, indent=1) + "\n", newline="\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
