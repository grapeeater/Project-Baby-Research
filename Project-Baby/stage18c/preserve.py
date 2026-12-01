"""Development only: are earlier abilities kept? Stage XVIII-b's learner and the new one, same tasks.

py -3.12 -m stage18c.preserve change [seeds]   Stage XVI: a law that changes inside one world
py -3.12 -m stage18c.preserve single [seeds]   one world: the new learner against Stage XVIII-b's
py -3.12 -m stage18c.preserve return [seeds]   the cost of the new rule: a changed law, then another
                                               world, then back to the changed law
"""
import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage16.measure import CONDITIONS, checks, summarize
from stage17.devlocks import locked
from stage17.explore import family
from stage18.run import probe_scenes, scene_for, train
from stage18b import dev_preserve
from stage18b.facts import facts_of
from stage18b.learner import Verified
from stage18c.learner import Contextual

ARMS = dict(stage18b=Verified, new=Contextual)
dev_preserve.ARMS.update(ARMS)          # workers import this module, so they see it too
WORLDS = dev_preserve.WORLDS
HERE = Path(__file__).resolve().parent
WORKERS = 5


def change(task):
    return dev_preserve.change(task)


def single(task):
    """One unchanged world: every learning action and what is established must be the same."""
    name, seed = task
    rules = locked(name, 72001 + (seed % 2))
    if rules is None:
        return None
    learners = [Verified("baby"), Contextual("baby")]
    seen = [set(), set()]
    first = None
    for index in range(150):
        scene = scene_for(rules, name, seed, "identity", index)
        a, b = (train(l, rules, scene, s)["log"] for l, s in zip(learners, seen))
        if a != b and first is None:
            first = index
    old, new = ([facts_of(m) for m in l.core] for l in learners)
    return dict(name=name, seed=seed, first_different_task=first, same_established=old == new,
                questions=len(probe_scenes(rules, name, seed, seen[0])))


def returning(task):
    """World X 90 tasks, X with its changed law 90, world Y 60, then the changed X again 30."""
    name, other, seed, arm = task
    x, y = family(name, seed), family(other, seed)
    learner = ARMS[arm]("baby")
    plan = [(x, name, False, 90), (x, name, True, 90), (y, other, False, 60), (x, name, True, 30)]
    visits, number = [], 0
    for rules, label, changed, count in plan:
        success = []
        for _ in range(count):
            scene = xii.training_scene(rules, label, seed, number)
            level = learner.level(scene)
            row = xii.run_episode(learner, rules, scene, changed, MAX_ACTIONS)
            learner.finish(level, row["solved"], len(scene.targets))
            success.append((bool(row["affected"]), bool(row["success"])))
            number += 1
        visits.append(success)
    return dict(world=name, other=other, seed=seed, arm=arm, visits=visits,
                memories=len(learner.worlds))


def save(kind, rows):
    (HERE / "dev").mkdir(exist_ok=True)
    stamp = 1
    while (HERE / "dev" / f"{kind}-{stamp}.json.gz").exists():
        stamp += 1
    with gzip.open(HERE / "dev" / f"{kind}-{stamp}.json.gz", "wt") as handle:
        json.dump(rows, handle)
    print("raw", f"dev/{kind}-{stamp}.json.gz")


def share(values):
    values = list(values)
    return round(sum(values) / len(values), 3) if values else None


def main(argv):
    mode = argv[0]
    count = int(argv[1]) if len(argv) > 1 else 3
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        if mode == "change":
            rows = list(pool.map(change, product(WORLDS, CONDITIONS,
                                                 range(72001, 72001 + count), ARMS), chunksize=1))
        elif mode == "single":
            rows = [r for r in pool.map(single, product(WORLDS, range(79001, 79001 + count))) if r]
        else:
            pairs = list(zip(WORLDS, WORLDS[1:] + WORLDS[:1]))
            rows = list(pool.map(returning, [(a, b, s, arm) for (a, b), s, arm in product(
                pairs, range(73001, 73001 + count), ARMS)], chunksize=1))
    save(mode, rows)
    if mode == "single":
        print(len(rows), "lifetimes | a different learning action:",
              sum(r["first_different_task"] is not None for r in rows),
              "| different established facts:", sum(not r["same_established"] for r in rows))
        return
    for arm in ARMS:
        mine = [r for r in rows if r["arm"] == arm]
        if mode == "change":
            out = summarize(mine)
            print(arm, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out.items()
                        if not k.endswith("_n") and k != "returns"})
            print("   checks", {k: bool(v) for k, v in checks(out).items()})
        else:
            hit = lambda r, v, n: [ok for affected, ok in r["visits"][v] if affected][:n]
            print(arm, len(mine), "lifetimes | affected tasks solved: first 5 back",
                  share(x for r in mine for x in hit(r, 3, 5)), "| all back",
                  share(x for r in mine for x in hit(r, 3, 99)), "| last 5 before leaving",
                  share(x for r in mine for x in hit(r, 1, 99)[-5:]))


if __name__ == "__main__":
    main(sys.argv[1:])
