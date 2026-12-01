"""Which fresh worlds Stage XVIII-c may use, and the lifetime sets they form.

Same rules as Stage XVIII-b's eligibility, with one addition and two changes:

* `q1`-`q12` are now **used** worlds: Stage XVIII-b ran them formally.  They count towards
  "new against every used world" and are never eligible again.
* Stage XVIII-c's fresh worlds are `r1`-`r12`.
* the seeds are new, so no seed is shared with an earlier formal run.

    py -3.12 -m stage18c.eligibility check r1        what an author may run: pass or fail per
                                                         requirement
    py -3.12 -m stage18c.eligibility record          all fresh worlds; writes eligibility.json
"""
import hashlib
import importlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random

import numpy as np

from stage11.env import check_family
from stage16 import novelty as first
from stage16b import eligibility as xvi
from stage17 import eligibility as xvii
from stage17 import tasks
from stage18 import eligibility as xviii
from stage18.run import Transfer

HERE = Path(__file__).resolve().parent
FRESH = tuple(f"r{i}" for i in range(1, 13))
SEEDS = tuple(range(99101, 99113))                 # every lifetime seed that could be run
CHECK_SEEDS = tuple(range(99101, 99125))
ALIKE = 0.7
MIN_SETS = 8
FEWEST_SEEDS, LIFETIMES = 6, 48


def load(name):
    return importlib.import_module("stage18c.sealed." + name).Family


def used():
    """Every prerequisite and lock rule already used, Stage XVIII-b's fresh worlds included."""
    prerequisites, lock_sets = xviii.used()
    for name in xviii.FRESH:
        cls = xviii.load(name)
        prerequisites = np.concatenate(
            [prerequisites, np.stack([xvi.required_pairs(cls(s)) for s in xviii.SEEDS])])
        lock_sets = np.concatenate(
            [lock_sets, np.stack([xvii.lock_pairs(cls(s)) for s in xviii.SEEDS])])
    from stage18b import eligibility as xviiib
    for name in xviiib.FRESH:
        cls = xviiib.load(name)
        prerequisites = np.concatenate(
            [prerequisites, np.stack([xvi.required_pairs(cls(s)) for s in xviiib.SEEDS])])
        lock_sets = np.concatenate(
            [lock_sets, np.stack([xvii.lock_pairs(cls(s)) for s in xviiib.SEEDS])])
    return prerequisites, lock_sets


def traps_and_chains(rules, rng, samples=200):
    """The two halves of tasks.supports, reported separately."""
    trapped = built = 0
    for _ in range(samples):
        scene = tasks.long_scene(rules, rng, rng.randrange(4, 7), 2, 2)
        if scene is None:
            continue
        built += 1
        goal = scene.goals[0]
        trapped += (tasks.feasible(rules, scene.targets, goal)
                    and bool(tasks.trap_pairs(rules, scene.targets, goal)))
    sizes = [tasks.long_scene(rules, rng, 10, 2, 5) for _ in range(40)]
    usable = [s for s in sizes if s is not None]
    chains = bool(usable) and (sum(tasks.feasible(rules, s.targets, s.goals[0]) for s in usable)
                               >= 0.4 * len(usable))
    traps = built >= samples / 2 and trapped >= built / 20 and all(
        make(rules, rng) is not None
        for make in (tasks.route_length, tasks.route_trap, tasks.route_trap))
    return bool(chains), bool(traps)


def check_seed(task):
    name, seed = task
    rules = load(name)(seed)
    from stage17 import measure
    chains, traps = traps_and_chains(rules, Random(f"support/{name}/{seed}"))
    if chains and traps:
        traps = (tasks.supports(rules, Random(f"support/{name}/{seed}")) and all(
            measure.build(rules, name, seed, kind, index, set()) is not None
            for kind in measure.KINDS if not kind.startswith("free_") for index in range(3))
            and tasks.training(rules, Random(seed)) is not None)
    return dict(prerequisite=xvi.prerequisite_expressible(rules),
                choices=not xvi.choices_expressible(rules),
                locks=bool(xvii.lock_pairs(rules).any())
                and xvi.prerequisite_expressible(xvii.LockOnly(rules)),
                long_chains=chains, traps=bool(traps))


def examine(name, prerequisites, lock_sets, pool):
    cls = load(name)
    problems = check_family(cls, CHECK_SEEDS)
    rows = list(pool.map(check_seed, [(name, s) for s in CHECK_SEEDS]))
    wanted = ("prerequisite", "choices", "locks", "long_chains", "traps")
    result = dict(interface=not problems, **{k: all(r[k] for r in rows) for k in wanted})
    mine = np.stack([xvi.required_pairs(cls(s)) for s in CHECK_SEEDS])
    mine_locks = np.stack([xvii.lock_pairs(cls(s)) for s in CHECK_SEEDS])
    result["new"] = bool(
        max(first.overlap(t, prerequisites) for t in mine) < first.REPEAT
        and max(first.overlap(t, lock_sets) for t in mine_locks) < first.REPEAT)
    result["eligible"] = all(result[k] for k in ("interface", *wanted, "new"))
    return result, mine, mine_locks


def sets_of(eligible, loader):
    """(sets, worlds A for which no set can be formed)."""
    made = {n: [loader(n)(s) for s in SEEDS] for n in eligible}

    def alike(a, b):
        return max(xviii.agreement(x, y) for x, y in zip(made[a], made[b])) >= xviii.AGREE

    good, bad = [], []
    for i, first_name in enumerate(eligible):
        names = [first_name]
        for other in eligible[i + 1:] + eligible[:i]:
            if len(names) == 4:
                break
            if alike(other, names[0]) or any(alike(other, n) for n in names[1:]):
                continue
            if len(names) == 3:
                def transfer(seed, a=names[0], x=other):
                    return Transfer(loader(a)(seed), loader(x)(seed))

                if check_family(transfer, SEEDS):
                    continue
            names.append(other)
        if len(names) == 4:
            good.append(names)
        else:
            bad.append(first_name)
    return good, bad


def main(argv):
    if argv[:1] not in (["check"], ["record"]):
        raise SystemExit(__doc__)
    prerequisites, lock_sets = used()
    with ProcessPoolExecutor(max_workers=8 if argv == ["record"] else 4) as pool:
        if argv[0] == "check":
            for name in argv[1:]:
                print(name, examine(name, prerequisites, lock_sets, pool)[0])
            return
        report, accepted = dict(worlds={}), []
        for name in FRESH:
            path = HERE / "sealed" / f"{name}.py"
            if not path.exists():
                continue
            result, mine, mine_locks = examine(name, prerequisites, lock_sets, pool)
            result["sha256"] = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            if result["eligible"]:
                closest = max((max(max(first.overlap(t, p) for t in mine),
                                   max(first.overlap(t, q) for t in mine_locks))
                               for _, p, q in accepted), default=0.0)
                result["closest_fresh_overlap"] = round(float(closest), 2)
                result["eligible"] = bool(closest < ALIKE)
                if result["eligible"]:
                    accepted.append((name, mine, mine_locks))
            report["worlds"][name] = result
        names = [name for name, _, _ in accepted]
        report["sets"], report["worlds_without_a_set"] = sets_of(names, load)
    (HERE / "eligibility.json").write_text(json.dumps(report, indent=1) + "\n", newline="\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
