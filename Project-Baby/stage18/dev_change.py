"""Development only: does a changed law inside one world still count as the same world?
py -3.12 -m stage18.dev_change [seeds]

The Stage XVI conditions and measures, previous (Planning) against the new learner, used worlds.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path

from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage16.measure import CONDITIONS, LENGTH, checks, summarize
from stage17.explore import family
from stage17.learner import Planning
from stage18.learner import Persisting

ARMS = dict(previous=Planning, new=Persisting)
WORLDS = ("alpha", "beta", "s2", "g7", "k1", "k3", "k5", "f6")
HERE = Path(__file__).resolve().parent


def run(task):
    name, condition, seed, arm = task
    rules = family(name, seed)
    learner = ARMS[arm]("baby")
    episodes, seen, false_rules = [], set(), 0
    for index in range(LENGTH):
        scene = xii.training_scene(rules, name, seed, index)
        level = learner.level(scene)
        row = xii.run_episode(learner, rules, scene, xii.changed_at(condition, index), MAX_ACTIONS)
        learner.finish(level, row["solved"], len(scene.targets))
        seen.add(xii.needed_set(rules, scene))
        false_rules += row["false_rules"] if arm == "previous" else 0
        episodes.append((bool(row["affected"]), bool(row["success"]), len(row["log"])))
    probes = []
    if condition == "change":
        from copy import copy
        for index in range(20):
            mine = copy(learner)
            mine.frozen = True
            scene = xii.probe_scene(rules, name, seed, "unaffected", index, seen)
            probes.append(bool(xii.run_episode(mine, rules, scene, True, 0)["success"]))
    memories = getattr(learner, "worlds", [None])
    return dict(family=name, condition=condition, seed=seed, arm=arm, episodes=episodes,
                probes=probes, false_rules=int(false_rules),
                false_facts=xii.false_facts(rules, learner.relations), memories=len(memories),
                events={k: getattr(learner, "events", []).count(k)
                        for k in ("search", "new", "settle", "false alarm")})


def main(argv):
    count = int(argv[0]) if argv else 3
    work = list(product(WORLDS, CONDITIONS, range(72001, 72001 + count), ARMS))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    stamp = 1
    while (HERE / "dev" / f"change-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"change-{stamp}.json").write_text(json.dumps(rows))
    for arm in ARMS:
        mine = [r for r in rows if r["arm"] == arm]
        out = summarize(mine)
        print(arm, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out.items()
                    if not k.endswith("_n") and k != "returns"})
        for condition in CONDITIONS:
            part = [r for r in mine if r["condition"] == condition]
            print("   ", condition, "memories", [r["memories"] for r in part])
            if arm == "new":
                print("    events", {k: sum(r["events"][k] for r in part) for k in part[0]["events"]})
    print(checks(summarize([r for r in rows if r["arm"] == "new"])))


if __name__ == "__main__":
    main(sys.argv[1:])
