"""Feasibility, used worlds only: one lifetime across several worlds. py -3.12 -m stage18.explore

Worlds visited A, B, C, A, unannounced. Arms: `current` (the Stage XVI learner, one memory),
`oracle` (told which world it is in; a separate learner each: an upper bound, not a candidate),
`wiped` (a new learner at every switch). Then D (A's prerequisites, another world's choices):
`fresh` against `primed` (a new learner handed A's prerequisite facts: the most transfer could give).
"""
import json
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
from pathlib import Path

from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage12.learner import pair_id
from stage16.learner import Returning
from stage17.explore import family

VISIT = 120
SETS = (("alpha", "g1", "k1", "beta"), ("beta", "k3", "s2", "g7"), ("s1", "k4", "alpha", "k5"),
        ("g1", "s2", "k6", "alpha"), ("k1", "g8", "f6", "s1"), ("k3", "alpha", "g7", "k8"),
        ("s2", "k5", "beta", "g1"), ("k4", "f7", "k2", "s2"))
HERE = Path(__file__).resolve().parent


class Shared:
    """A's prerequisite rule with another world's choices."""
    def __init__(self, a, x):
        self.requires, self.right = a.requires, x.right


def play(learner, rules, name, seed, start, count, seen):
    rows = []
    for index in range(start, start + count):
        scene = xii.training_scene(rules, name, seed, index)
        level = learner.level(scene)
        row = xii.run_episode(learner, rules, scene, False, MAX_ACTIONS)
        learner.finish(level, row["solved"], len(scene.targets))
        seen.add(xii.needed_set(rules, scene))
        rows.append(row["success"])
    return rows


def probes(learner, rules, name, seed, seen):
    learner.relations.tier()
    out = []
    for index in range(20):
        copy = deepcopy(learner)
        copy.frozen = True
        scene = xii.probe_scene(rules, name, seed, "compose", index, seen)
        out.append(xii.run_episode(copy, rules, scene, False, 0)["success"])
    return sum(out) / len(out)


def reach(rows):
    for k in range(10, len(rows) + 1):
        if sum(rows[k - 10:k]) >= 9:
            return k
    return len(rows) + 1


def contradiction_delay(learner, rules, name, seed):
    """Episodes in a new world until an action contradicts a proven prerequisite of the old."""
    mine = deepcopy(learner)
    old = set(mine.relations.yes)
    for index in range(40):
        scene = xii.training_scene(rules, name, seed, 1000 + index)
        row = xii.run_episode(deepcopy(mine), rules, scene, False, MAX_ACTIONS)
        dials = [0] * len(scene.targets)
        for target, _, advanced in row["log"]:
            if advanced:
                if any(j != target and dials[j] < 2
                       and pair_id(scene.targets[target], scene.targets[j]) in old
                       for j in range(len(dials))):
                    return index + 1
                dials[target] += 1
    return None


def run(task):
    names, seed = task
    worlds = [family(n, seed) for n in names[:3]]
    out = dict(sets=names, seed=seed)
    for arm in ("current", "oracle", "wiped"):
        keep, seen, visits = {}, [set(), set(), set()], []
        learner = Returning("baby")
        for visit, w in enumerate((0, 1, 2, 0)):
            if arm == "oracle":
                learner = keep.setdefault(w, Returning("baby"))
            elif arm == "wiped":
                learner = Returning("baby")
            before = None
            if visit == 3:
                before = probes(learner, worlds[0], names[0], seed, seen[0])
            rows = play(learner, worlds[w], names[w], seed, visit * VISIT, VISIT, seen[w])
            visits.append(dict(first10=sum(rows[:10]) / 10, to90=reach(rows),
                               late=sum(rows[-30:]) / 30,
                               false=xii.false_facts(worlds[w], learner.relations),
                               probes_before=before))
            if visit == 0:
                visits[0]["probes_after"] = probes(learner, worlds[0], names[0], seed, seen[0])
                if arm == "current":
                    out["delay"] = contradiction_delay(learner, worlds[1], names[1], seed)
                    first = deepcopy(learner)
        out[arm] = visits
    shared = Shared(worlds[0], family(names[3], seed))
    for arm in ("fresh", "primed"):
        learner = Returning("baby")
        if arm == "primed":
            learner.relations = deepcopy(first.relations)
        rows = play(learner, shared, names[0] + "+" + names[3], seed, 0, VISIT, set())
        out[arm] = dict(to90=reach(rows), first30=sum(rows[:30]) / 30, late=sum(rows[-30:]) / 30)
    return out


def mean(values):
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 3) if values else None


if __name__ == "__main__":
    work = list(product(SETS, range(74001, 74005)))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    stamp = 1
    while (HERE / "dev" / f"worlds-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"worlds-{stamp}.json").write_text(json.dumps(rows))
    for arm in ("current", "oracle", "wiped"):
        print(arm)
        for v, label in enumerate(("A", "B", "C", "A again")):
            cell = [r[arm][v] for r in rows]
            print("   ", label, {k: mean(c[k] for c in cell) for k in
                                 ("first10", "to90", "late", "false", "probes_before",
                                  "probes_after") if k in cell[0]})
    print("A probes after first visit vs on return (oracle):",
          mean(r["oracle"][0]["probes_after"] for r in rows),
          mean(r["oracle"][3]["probes_before"] for r in rows))
    print("episodes until a proven prerequisite is contradicted:",
          sorted((r["delay"] or 99) for r in rows))
    for arm in ("fresh", "primed"):
        print("D", arm, {k: mean(r[arm][k] for r in rows) for k in ("to90", "first30", "late")},
              "median to90", sorted(r[arm]["to90"] for r in rows)[len(rows) // 2])
