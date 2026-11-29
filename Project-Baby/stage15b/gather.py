"""Feasibility, used worlds only: per-episode records, so confidence rules can be compared offline."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
from pathlib import Path

from stage11.env import MAX_ACTIONS, closure
from stage12 import study as xii
from stage12.learner import pair_id
from stage15.measure import EPISODES, family
from stage15b.learner import Knowing


def run(task):
    name, seed = task
    rules = family(name, seed)
    learner = Knowing("baby")
    seen, training = set(), []
    for index in range(EPISODES):
        scene = xii.training_scene(rules, name, seed, index)
        learner.start(scene)
        level = learner.level(scene)
        row = xii.run_episode(learner, rules, scene, False, MAX_ACTIONS)
        zero = bool(row["solved"] and learner.slips == 0)
        training.append(dict(level=level, size=len(scene.targets), solved=bool(row["solved"]),
                             slips=int(learner.slips), zero=zero))
        learner.finish(level, row["solved"], len(scene.targets))
        seen.add(xii.needed_set(rules, scene))
    learner.relations.tier()
    probes = []
    for kind in ("compose", "trap"):
        for index in range(20):
            copy = deepcopy(learner)
            copy.frozen = True
            scene = xii.probe_scene(rules, name, seed, kind, index, seen)
            copy.start(scene)
            level = copy.level(scene)
            stated = copy.stated(level, len(scene.targets))
            row = xii.run_episode(copy, rules, scene, False, 0)
            need = closure(rules, scene.targets, scene.goals)
            links = [pair_id(scene.targets[i], scene.targets[j]) for i in need for j in need
                     if i != j and rules.requires(scene.targets[i], scene.targets[j])]
            probes.append(dict(stated=stated, level=level, size=len(scene.targets), success=row["success"],
                               links_proven=all(p in learner.relations.yes for p in links)))
    return dict(family=name, seed=seed, training=training, probes=probes)


if __name__ == "__main__":
    first = int(sys.argv[1]) if len(sys.argv) > 1 else 72001
    work = (list(product(("g4", "g5", "f4"), range(first, first + 12)))
            + list(product(("alpha", "g7", "f6", "s2"), range(first, first + 12))))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    out = Path(__file__).resolve().parent / "dev"
    stamp = 1
    while (out / f"episodes-{stamp}.json").exists():
        stamp += 1
    (out / f"episodes-{stamp}.json").write_text(json.dumps(rows))
    print("saved", stamp, len(rows))
