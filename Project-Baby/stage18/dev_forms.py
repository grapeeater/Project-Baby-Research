"""Development only: whole lifetimes in worlds with the new rule shapes.
py -3.12 -m stage18.dev_forms [seeds]

150 ordinary tasks, then: wrong beliefs left, stored false facts, success on unseen probes and on
long chains. `previous` is the Stage XVII learner.
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage12.learner import TUPLES
from stage17 import tasks
from stage17.learner import Planning
from stage18.learner import Persisting
from stage18.oddforms import FORMS, Odd
from stage18.run import frozen

HERE = Path(__file__).resolve().parent
NAMES = ("alpha", "k1", "g7", "beta")
ARMS = dict(previous=Planning, new=Persisting)


def run(task):
    name, form, seed, arm = task
    rules = Odd(name, seed, form)
    learner = ARMS[arm]("baby")
    seen, started = set(), time.process_time()
    for index in range(150):
        scene = xii.training_scene(rules, name + form, seed, index)
        level = learner.level(scene)
        row = xii.run_episode(learner, rules, scene, False, MAX_ACTIONS)
        learner.finish(level, row["solved"], len(scene.targets))
        seen.add(xii.needed_set(rules, scene))
    probes, long = [], []
    for index in range(40):
        kind = "compose" if index < 20 else "trap"
        scene = xii.probe_scene(rules, name + form, seed, kind, index % 20, seen)
        mine = frozen(learner)
        level = mine.level(scene)
        stated = mine.stated(level, len(scene.targets))
        row = xii.run_episode(mine, rules, scene, False, 0)
        probes.append((int(row["success"]), round(stated, 3)))
    for index in range(10):
        scene = tasks.long(rules, Random(f"forms-long/{name}/{form}/{seed}/{index}"), 8)
        if scene is not None:
            long.append(int(xii.run_episode(frozen(learner), rules, scene, False, 0)["success"]))
    wrong = sum((learner.relations.probability(t, u) > 0.5) != rules.requires(t, u)
                for t in TUPLES for u in TUPLES if t != u)
    return dict(name=name, form=form, seed=seed, arm=arm, probes=probes, long=long, wrong=wrong,
                false_facts=xii.false_facts(rules, learner.relations),
                proven=len(learner.relations.yes), tier=learner.relations.tier(),
                workspace=int(len(learner.worlds)) if arm == "new" else 1,
                seconds=time.process_time() - started)


def main(argv):
    count = int(argv[0]) if argv else 2
    work = list(product(NAMES, FORMS, range(72001, 72001 + count), ARMS))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    stamp = 1
    while (HERE / "dev" / f"forms-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"forms-{stamp}.json").write_text(json.dumps(rows))
    for form in FORMS:
        for arm in ARMS:
            mine = [r for r in rows if r["form"] == form and r["arm"] == arm]
            probes = [p for r in mine for p in r["probes"]]
            long = [x for r in mine for x in r["long"]]
            print(f"{form:9} {arm:9} probes {sum(a for a, _ in probes) / len(probes):.3f}"
                  f" long {sum(long) / max(1, len(long)):.3f}"
                  f" wrong-belief lifetimes {sum(r['wrong'] > 0 for r in mine)}/{len(mine)}"
                  f" wrong pairs {sorted(r['wrong'] for r in mine)}"
                  f" false facts {sum(r['false_facts'] for r in mine)}"
                  f" proven {sum(r['proven'] for r in mine) // len(mine)}"
                  f" s {sum(r['seconds'] for r in mine) / len(mine):.0f}"
                  f" memories {max(r['workspace'] for r in mine)}")


if __name__ == "__main__":
    main(sys.argv[1:])
