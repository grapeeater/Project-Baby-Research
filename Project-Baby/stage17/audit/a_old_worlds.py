"""Preserved abilities: the Stage XVII learner (Planning), no locks, on the six worlds the handoff's
J8 names, on unregistered seeds. Child-style probes (compose and trap), audit physics.

py -3.12 stage17/audit/a_old_worlds.py [n_seeds] [workers]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path

import audit_common as A
from a15_16_rerun import needed_set
from audit_common import TOP

HERE = Path(__file__).resolve().parent
WORLDS = ("alpha", "beta", "toddler", "s2", "g2", "g7")


def play(lr, rules, scene, limit):
    need = needed_set(rules, scene)
    lr.start(scene)
    w = A.World(rules, scene.targets, False)
    used, bad = 0, 0
    for _ in range(limit or 2 * len(need) + 2):
        before = tuple(w.d)
        act = lr.choose(before, frozenset())
        if act is None:
            break
        ok, newly, spared = w.step(*act)
        lr.observe(before, act, ok)
        used += 1
        if not lr.frozen:
            bad += sum(not mask >> rules.right(False, s, a) & 1 for s, a, mask in lr.written)
        if all(w.d[g] == TOP for g in scene.goals):
            break
    solved = all(w.d[g] == TOP for g in scene.goals)
    return solved, solved and used <= 2 * len(need) + 2, bad


def run(task):
    from stage12 import study as xii
    from stage15.measure import family
    from stage17.learner import Planning
    name, seed = task
    rules = family(name, seed)
    lr = Planning("baby")
    seen, ever = set(), 0
    for i in range(150):
        scene = xii.training_scene(rules, name, seed, i)
        level = lr.level(scene)
        solved, _, bad = play(lr, rules, scene, 80)
        lr.finish(level, solved, len(scene.targets))
        ever += bad + A.bad_relation(rules.requires, lr.relations) + len(lr.locking.yes)
        seen.add(xii.needed_set(rules, scene))
    lr.relations.tier()
    probes = []
    for kind in ("compose", "trap"):
        for i in range(20):
            c = deepcopy(lr)
            c.frozen = True
            scene = xii.probe_scene(rules, name, seed, kind, i, seen)
            c.start(scene)
            stated = c.stated(c.level(scene), len(scene.targets))
            probes.append((bool(play(c, rules, scene, 0)[1]), stated))
    return dict(task=task, false_ever=ever, wrong=A.wrong_beliefs(rules.requires, lr.relations), probes=probes)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    work = [(w, s) for w in WORLDS for s in range(990001, 990001 + n)]
    with ProcessPoolExecutor(max_workers=int(sys.argv[2]) if len(sys.argv) > 2 else 3) as pool:
        outs = list(pool.map(run, work, chunksize=1))
    json.dump(outs, open(HERE / "out_old_worlds.json", "w"))
    for w in WORLDS:
        mine = [o for o in outs if o["task"][0] == w]
        p = [x for o in mine for x in o["probes"]]
        print(w, "lifetimes", len(mine), "probes %.4f" % (sum(a for a, _ in p) / len(p)),
              "stated %.4f" % (sum(b for _, b in p) / len(p)), "false", sum(o["false_ever"] for o in mine),
              "wrong beliefs (false positive, missed)", [o["wrong"] for o in mine])
