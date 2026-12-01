"""Stage XVIII-c: are the earlier abilities preserved?

The Stage XVIII-b development harness, with the Stage XVIII-c learner added as an arm.  Worlds
are all used worlds.

    py -3.12 -m stage18c.dev_preserve change [seeds]
    py -3.12 -m stage18c.dev_preserve single [seeds]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage16.measure import CONDITIONS, LENGTH, checks, summarize
from stage17.devlocks import locked
from stage17.explore import family
from stage17.learner import Planning
from stage18.learner import Persisting
from stage18b.learner import Verified
from stage18c.learner import Contextual

ARMS = dict(stage17=Planning, stage18=Persisting, stage18b=Verified, contextual=Contextual)
WORLDS = ("alpha", "beta", "s2", "g7", "k1", "k3", "k5", "f6")
HERE = Path(__file__).resolve().parent


def change(task):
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
        false_rules += row["false_rules"] if arm == "stage17" else 0
        episodes.append((bool(row["affected"]), bool(row["success"]), len(row["log"])))
    probes = []
    if condition == "change":
        from copy import copy
        for index in range(20):
            mine = copy(learner)
            mine.frozen = True
            scene = xii.probe_scene(rules, name, seed, "unaffected", index, seen)
            probes.append(bool(xii.run_episode(mine, rules, scene, True, 0)["success"]))
    return dict(family=name, condition=condition, seed=seed, arm=arm, episodes=episodes,
                probes=probes, false_rules=int(false_rules),
                false_facts=xii.false_facts(rules, learner.relations),
                memories=len(getattr(learner, "worlds", [None])))


def single(task):
    """Every learning action, stored fact and twenty examination questions."""
    from stage17.world import run_episode
    from stage18.run import frozen, probe_scenes, scene_for, train
    name, seed = task
    rules = locked(name, 72001 + (seed % 2))
    if rules is None:
        return None
    old, new = Planning("baby"), Contextual("baby")
    a_seen, b_seen = set(), set()
    first = None
    for index in range(150):
        scene = scene_for(rules, name, seed, "identity", index)
        a = train(old, rules, scene, a_seen)["log"]
        b = train(new, rules, scene, b_seen)["log"]
        if a != b and first is None:
            first = index
    facts = (old.relations.yes == new.relations.yes and old.relations.no == new.relations.no
             and old.locking.yes == new.locking.yes and old.locking.no == new.locking.no)
    questions = 0
    for scene in probe_scenes(rules, name, seed, a_seen):
        questions += (run_episode(frozen(old), rules, scene, False, 0)["log"]
                      != run_episode(frozen(new), rules, scene, False, 0)["log"])
    return dict(name=name, seed=seed, first_different_task=first, same_facts=bool(facts),
                different_questions=questions, memories=len(new.worlds),
                searches=new.events.count("search"))


def save(kind, rows):
    (HERE / "dev").mkdir(exist_ok=True)
    stamp = 1
    while (HERE / "dev" / f"{kind}-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"{kind}-{stamp}.json").write_text(json.dumps(rows))
    print("raw", f"dev/{kind}-{stamp}.json")


def main(argv):
    mode = argv[0]
    count = int(argv[1]) if len(argv) > 1 else 2
    with ProcessPoolExecutor(max_workers=8) as pool:
        if mode == "change":
            rows = list(pool.map(change, product(WORLDS, CONDITIONS,
                                                 range(72001, 72001 + count), ARMS),
                                chunksize=1))
        else:
            rows = [r for r in pool.map(single, product(WORLDS, range(79001, 79001 + count)))
                    if r]
    save(mode, rows)
    if mode == "single":
        print(len(rows), "lifetimes | a different learning action:",
              sum(r["first_different_task"] is not None for r in rows), "| different facts:",
              sum(not r["same_facts"] for r in rows), "| different questions:",
              sum(r["different_questions"] for r in rows), "| more than one memory:",
              sum(r["memories"] > 1 for r in rows), "| searches:",
              sum(r["searches"] for r in rows))
        return
    for arm in ARMS:
        mine = [r for r in rows if r["arm"] == arm]
        out = summarize(mine)
        print(arm, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out.items()
                    if not k.endswith("_n") and k != "returns"})
        print("   checks", {k: bool(v) for k, v in checks(out).items()})
        print("   second memory made for a changed law:",
              sum(r["memories"] > 1 for r in mine), "of", len(mine))


if __name__ == "__main__":
    main(sys.argv[1:])
