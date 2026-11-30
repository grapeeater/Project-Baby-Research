"""Development only: can she find lock rules of shapes she has never had, from experience alone?

py -3.12 -m stage18.dev_forms_locks [seeds]

A used world with its lock rule replaced by a shape the Stage XVII audit used. (The audit script's
sixth shape, `maxmin`, holds for no pair at all and is left out; it is in oddlocks-1.json.) 150
ordinary learning tasks, then unseen frozen probes: order traps, route traps and long tasks.
`unlearned` is the same learner with her lock knowledge removed, so the gain from what she learned
about locks is the difference. `previous` is the Stage XVII learner.
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from stage11.env import TOP, closure
from stage12.learner import TUPLES
from stage17 import tasks
from stage17.explore import family
from stage17.learner import Planning
from stage17.world import false_locks, locks, run_episode
from stage18.forms import Broad
from stage18.learner import Persisting
from stage18.run import frozen, train

HERE = Path(__file__).resolve().parent
NAMES = ("alpha", "k1", "g7", "beta")
FORMS = ("either", "product", "three", "either2", "perm")
ARMS = dict(previous=Planning, new=Persisting)


class Odd:
    def __init__(self, base, which):
        self.right, self.requires, self.which = base.right, base.requires, which

    def locks(self, f, o):
        if self.which == "either":           # either of two unrelated conditions
            return (f[0] == o[1] and f[2] > o[2]) or (sum(f) - sum(o) == 3)
        if self.which == "product":          # a product, not a sum
            return (f[0] * o[0]) % 4 == 2 and f[1] != o[1]
        if self.which == "three":            # two conditions on sums plus a third condition
            return sum(f) - sum(o) in (1, 2) and f[0] != o[0] and f[1] >= o[1]
        if self.which == "either2":          # the usual shape, or a second unrelated rule
            return (sum(f) - sum(o) in (1, 2) and f[0] != o[0]) or (f[1] == o[2] and f[2] < o[2])
        return sorted(f) == sorted(o)        # "perm": same values in another order


def run(task):
    name, which, seed, arm = task
    rules = Odd(family(name, seed), which)
    learner = ARMS[arm]("baby")
    seen, started = set(), time.process_time()
    for index in range(150):
        scene = tasks.training(rules, Random(f"oddlock/{name}/{which}/{seed}/{index}"))
        train(learner, rules, scene, seen)
    unlearned = frozen(learner)
    unlearned.locking = Broad()
    if arm == "new":
        unlearned.worlds = [dict(m, locking=Broad()) for m in learner.worlds]
    results = {label: dict(order=[], route=[], long=[]) for label in ("learned", "unlearned")}
    scenes = []
    for index in range(20):
        order = tasks.order_trap(rules, Random(f"oddlock-o/{name}/{which}/{seed}/{index}"), seen)
        if order is not None:
            scenes.append(("order", order, None))
        made = tasks.route_trap(rules, Random(f"oddlock-r/{name}/{which}/{seed}/{index}"))
        if made is not None:
            scenes.append(("route", made[0], made[1]))
        long = tasks.long(rules, Random(f"oddlock-l/{name}/{which}/{seed}/{index}"), 8 + index % 3)
        if long is not None:
            scenes.append(("long", long, None))
    for label, who in (("learned", frozen(learner)), ("unlearned", unlearned)):
        for kind, scene, right in scenes:
            row = run_episode(frozen(who), rules, scene, False, 40 if kind == "route" else 0)
            if kind == "route":
                reached = sum(1 for target, _, ok in row["log"] if ok and target == right)
                win = reached == TOP and row["used"] <= TOP * len(
                    closure(rules, scene.targets, (right,))) + 2
            else:
                win = row["success"]
            results[label][kind].append(int(win))
    lock = learner.locking
    wrong = sum((lock.probability(t, u) > 0.5) != locks(rules, t, u)
                for t in TUPLES for u in TUPLES if t != u)
    return dict(name=name, form=which, seed=seed, arm=arm, results=results, wrong=wrong,
                false_facts=false_locks(rules, lock), known=len(lock.yes), tier=lock.tier(),
                pairs=sum(locks(rules, t, u) for t in TUPLES for u in TUPLES if t != u),
                memories=len(learner.worlds) if arm == "new" else 1,
                supported=bool(tasks.supports(rules, Random(f"oddlock-s/{name}/{which}"))),
                seconds=time.process_time() - started)


def main(argv):
    count = int(argv[0]) if argv else 2
    work = list(product(NAMES, FORMS, range(72001, 72001 + count), ARMS))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    stamp = 1
    while (HERE / "dev" / f"oddlocks-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"oddlocks-{stamp}.json").write_text(json.dumps(rows))
    print("raw", f"dev/oddlocks-{stamp}.json")
    for which in FORMS:
        for arm in ARMS:
            mine = [r for r in rows if r["form"] == which and r["arm"] == arm]

            def share(label, kind):
                values = [x for r in mine for x in r["results"][label][kind]]
                return f"{sum(values) / len(values) * 100:5.1f}" if values else "  -  "

            print(f"{which:8} {arm:8} order {share('learned', 'order')}/{share('unlearned', 'order')}"
                  f" route {share('learned', 'route')}/{share('unlearned', 'route')}"
                  f" long {share('learned', 'long')}/{share('unlearned', 'long')}"
                  f" | locks known {sum(r['known'] for r in mine) // len(mine):3} of {mine[0]['pairs']:3}"
                  f" tiers {sorted(r['tier'] for r in mine)}"
                  f" wrong pairs {sum(r['wrong'] for r in mine) // len(mine)}"
                  f" false facts {sum(r['false_facts'] for r in mine)}"
                  f" memories {max(r['memories'] for r in mine)}"
                  f" s {sum(r['seconds'] for r in mine) / len(mine):.0f}")
    print("shapes that offer the registered lock tasks:",
          sorted({r["form"] for r in rows if r["supported"]}))


if __name__ == "__main__":
    main(sys.argv[1:])
