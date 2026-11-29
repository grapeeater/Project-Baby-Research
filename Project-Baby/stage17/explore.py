"""Feasibility, used worlds only. py -3.12 -m stage17.explore long"""
import importlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
from pathlib import Path
from random import Random

from stage11.env import MAX_ACTIONS, closure
from stage12 import study as xii
from stage12.learner import pair_id
from stage14.learner import Testing
from stage15 import measure as xv
from stage16.learner import Returning
from stage16b.eligibility import load
from stage17.env import long_scene

ARMS = dict(child=Testing, previous=Returning)
WORLDS = ("alpha", "beta", "s1", "s2", "g1", "g7", "g8", "f6", "f7",
          "k1", "k2", "k3", "k4", "k5", "k6", "k8")


def family(name, seed):
    if name.startswith("k"):
        return load(name)(seed)
    if name.startswith("f"):
        return importlib.import_module("stage13.sealed." + name).Family(seed)
    return xv.family(name, seed)


def trained(name, seed, arm):
    rules = family(name, seed)
    learner = ARMS[arm]("baby")
    seen = set()
    for index in range(150):
        scene = xii.training_scene(rules, name, seed, index)
        level = learner.level(scene) if arm != "child" else None
        row = xii.run_episode(learner, rules, scene, False, MAX_ACTIONS)
        if arm != "child":
            learner.finish(level, row["solved"], len(scene.targets))
        seen.add(xii.needed_set(rules, scene))
    learner.relations.tier()
    return rules, learner, seen


def attempt(learner, rules, scene):
    copy = deepcopy(learner)
    copy.frozen = True
    clock = time.perf_counter()
    row = xii.run_episode(copy, rules, scene, False, MAX_ACTIONS)
    need = closure(rules, scene.targets, scene.goals)
    unknown = sum(pair_id(scene.targets[i], scene.targets[j]) not in learner.relations.yes
                  for i in need for j in need
                  if i != j and rules.requires(scene.targets[i], scene.targets[j]))
    context = learner.contexts[learner.current]
    guesses = sum((step, scene.targets[i]) not in context.own for i in need for step in (0, 1))
    return dict(success=row["success"], solved=row["solved"], used=len(row["log"]),
                shortest=row["shortest"], unproven_links=int(unknown), untried_choices=int(guesses),
                slowest_s=row["slowest_s"], seconds=time.perf_counter() - clock)


def long_task(task):
    name, seed, arm = task
    rules, learner, seen = trained(name, seed, arm)
    short = [attempt(learner, rules, xii.probe_scene(rules, name, seed, "compose", i, seen))
             for i in range(20)]
    long = []
    for index in range(20):
        rng = Random(f"xvii-long/{name}/{seed}/{index}")
        scene = long_scene(rules, rng, 8 + index % 3)
        if scene is not None:
            long.append(attempt(learner, rules, scene))
    return dict(family=name, seed=seed, arm=arm, short=short, long=long)


def mean(values):
    values = list(values)
    return round(sum(values) / len(values), 3) if values else None


if __name__ == "__main__":
    work = list(product(WORLDS, range(72001, 72005), ARMS))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(long_task, work, chunksize=1))
    out = Path(__file__).resolve().parent / "dev"
    stamp = 1
    while (out / f"long-{stamp}.json").exists():
        stamp += 1
    (out / f"long-{stamp}.json").write_text(json.dumps(rows))
    for arm in ARMS:
        mine = [r for r in rows if r["arm"] == arm]
        every = [p for r in mine for p in r["long"]]
        solved = [p for p in every if p["solved"]]
        print(arm, "short", mean(p["success"] for r in mine for p in r["short"]),
              "| long", mean(p["success"] for p in every), "n", len(every),
              "| solved at all", mean(p["solved"] for p in every),
              "| actions/shortest on solved", mean(p["used"] / p["shortest"] for p in solved),
              "| slowest step s", round(max(p["slowest_s"] for p in every), 3))
        print("    per world", {n: mean(p["success"] for r in mine if r["family"] == n
                                        for p in r["long"]) for n in WORLDS})
        print("    shortest actions", sorted({p["shortest"] for p in every}),
              "| built per world", min(len(r["long"]) for r in mine))
        print("    failed long tasks with an unproven link:",
              mean(p["unproven_links"] > 0 for p in every if not p["success"]),
              "with an untried choice:",
              mean(p["untried_choices"] > 0 for p in every if not p["success"]))
