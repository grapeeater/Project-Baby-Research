"""Feasibility, used worlds only: save what she knows after training, and each probe scene."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
from pathlib import Path

from stage11.env import MAX_ACTIONS, closure
from stage12 import study as xii
from stage12.learner import pair_id
from stage15.learner import Settling
from stage15.measure import EPISODES, family


def run(task):
    name, seed = task
    rules = family(name, seed)
    learner = Settling("baby")
    seen = set()
    for index in range(EPISODES):
        scene = xii.training_scene(rules, name, seed, index)
        level = learner.level(scene)
        row = xii.run_episode(learner, rules, scene, False, MAX_ACTIONS)
        learner.learn_calibration(level, row["success"], len(scene.targets))
        seen.add(xii.needed_set(rules, scene))
    tier = learner.relations.tier()
    probes = []
    for kind in ("compose", "trap"):
        for index in range(20):
            copy = deepcopy(learner)
            copy.frozen = True
            scene = xii.probe_scene(rules, name, seed, kind, index, seen)
            copy.start(scene)
            level = copy.level(scene)
            row = xii.run_episode(copy, rules, scene, False, 0)
            need = closure(rules, scene.targets, scene.goals)
            links = [pair_id(scene.targets[i], scene.targets[j]) for i in need for j in need
                     if i != j and rules.requires(scene.targets[i], scene.targets[j])]
            probes.append(dict(kind=kind, targets=scene.targets, goals=scene.goals, level=level,
                               success=row["success"],
                               links_proven=all(p in learner.relations.yes for p in links)))
    relations = learner.relations
    return dict(family=name, seed=seed, tier=tier, yes=sorted(relations.yes),
                no=sorted(relations.no), some=[sorted(g) for g in relations.some], probes=probes)


if __name__ == "__main__":
    work = (list(product(("g4", "g5", "f4"), range(72001, 72013)))
            + list(product(("alpha", "g7", "f6", "s2"), range(72001, 72004))))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    out = Path(__file__).resolve().parent / "dev" / "knowledge-1.json"
    out.write_text(json.dumps(rows))
    for r in rows:
        print(r["family"], r["seed"], r["tier"], len(r["yes"]), len(r["no"]), len(r["some"]),
              sum(p["links_proven"] for p in r["probes"]), sum(p["success"] for p in r["probes"]))
