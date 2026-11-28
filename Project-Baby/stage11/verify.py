"""Check saved Stage XI results. py -3.12 -m stage11.verify

Uses its own physics, shortest-solution search and rule bookkeeping. For every lifetime it
  1. replays each logged action and recomputes success, solved and shortest (breadth-first);
  2. regenerates each task from its seed and checks the law schedule;
  3. checks probe novelty from the logged training tasks;
  4. reruns the learner on its own physics, and after every action compares all stored choice
     rules with a snapshot: every rule newly written must allow the law then in force, and every
     prerequisite fact must be true. The rerun must reproduce the logs.
Stable-condition checkpoints are restored and their probes repeated.
"""
import gzip
import json
import pickle
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from stage11.env import MAX_ACTIONS, TUPLES
from stage11.learner import Learner, pair_bit
from stage11.study import changed_at, family_class, probe_scene, training_scene

RESULTS = Path(__file__).resolve().parent / "results"


def required(family, targets, i):
    return [j for j, other in enumerate(targets)
            if j != i and family.requires(targets[i], other)]


def advance(family, targets, changed, dials, action):
    i, choice = action
    level = dials[i]
    ok = (level < 2 and all(dials[j] == 2 for j in required(family, targets, i))
          and choice == family.right(changed, level, targets[i]))
    return (dials[:i] + (level + 1,) + dials[i + 1:]) if ok else dials, ok


def shortest(family, targets, goals, changed):
    frontier = [(0,) * len(targets)]
    seen = set(frontier)
    for depth in range(40):
        if any(all(d[g] == 2 for g in goals) for d in frontier):
            return depth
        following = []
        for dials in frontier:
            for i in range(len(targets)):
                for choice in range(4):
                    new, _ = advance(family, targets, changed, dials, (i, choice))
                    if new not in seen:
                        seen.add(new)
                        following.append(new)
        frontier = following
    raise AssertionError("Goal unreachable")


def needed(family, targets, goals):
    found = set(goals)
    stack = list(goals)
    while stack:
        for j in required(family, targets, stack.pop()):
            if j not in found:
                found.add(j)
                stack.append(j)
    return frozenset(targets[i] for i in found)


def check_row(family, row):
    targets = tuple(map(tuple, row["targets"]))
    goals, changed = row["goals"], row["changed"]
    dials, solved = (0,) * len(targets), False
    for i, choice, outcome in row["log"]:
        assert not solved, "Action after the goal"
        dials, ok = advance(family, targets, changed, dials, (i, choice))
        assert ok == bool(outcome), "Outcome differs"
        solved = all(dials[g] == 2 for g in goals)
    best = shortest(family, targets, goals, changed)
    assert best == row["shortest"], "Shortest solution differs"
    assert solved == row["solved"], "Solved differs"
    assert row["success"] == (solved and len(row["log"]) <= best + 2), "Success differs"
    return targets, tuple(goals)


def drive(learner, family, scene, changed, limit, check):
    """The learner on this module's physics. Returns (log, false rules, rules written)."""
    learner.start(scene)
    targets = scene.targets
    dials = (0,) * len(targets)
    log, false_rules, written = [], 0, 0
    for _ in range(limit or shortest(family, targets, scene.goals, changed) + 2):
        action = learner.choose(dials)
        if action is None:
            break
        if check:
            snapshot = [dict(c.own) for c in learner.contexts]
        new, ok = advance(family, targets, changed, dials, action)
        learner.observe(dials, action, ok)
        if check:
            old = {item for own in snapshot for item in own.items()}
            for context in learner.contexts:
                for (step, attrs), mask in context.own.items():
                    if ((step, attrs), mask) not in old:      # not an unchanged or copied rule
                        written += 1
                        false_rules += not mask >> family.right(changed, step, attrs) & 1
        dials = new
        log.append([action[0], action[1], int(ok)])
        if all(dials[g] == 2 for g in scene.goals):
            break
    return log, false_rules, written


def check_file(path):
    with gzip.open(path, "rt") as handle:
        data = json.load(handle)
    name, condition, seed, arm = (data[k] for k in ("family", "condition", "lifetime", "arm"))
    family = family_class(name)(seed)
    learner = Learner(arm)
    seen, false_rules, written, actions = set(), 0, 0, 0
    probes = list(data["probes"])

    def check_probes(when, source):
        nonlocal actions
        for row in (p for p in probes if p["when"] == when):
            targets, goals = check_row(family, row)
            scene = probe_scene(family, name, seed, row["kind"], row["index"], seen)
            assert (scene.targets, scene.goals) == (targets, goals), "Probe task differs"
            assert row["changed"] == (when == "after")
            if row["kind"] != "unaffected":
                assert needed(family, targets, goals) not in seen, "Probe was not new"
            copy = pickle.loads(source)
            copy.frozen = True
            if arm == "blank":
                copy = Learner(arm)
                copy.frozen = True
            log, _, _ = drive(copy, family, scene, row["changed"], 0, False)
            assert log == row["log"], "Probe did not reproduce"
            actions += len(row["log"])

    for index, row in enumerate(data["episodes"]):
        if condition == "change" and index == 90:
            check_probes("before", pickle.dumps(learner))
        targets, goals = check_row(family, row)
        scene = training_scene(family, name, seed, index)
        assert (scene.targets, scene.goals) == (targets, goals), "Training task differs"
        assert row["changed"] == changed_at(condition, index), "Law schedule differs"
        log, bad, count = drive(learner, family, scene, row["changed"], MAX_ACTIONS, True)
        assert log == row["log"], "Lifetime did not reproduce"
        false_rules += bad
        written += count
        actions += len(row["log"])
        seen.add(needed(family, targets, goals))
    restored = 0
    if arm == "baby" and condition == "stable":
        saved = (RESULTS / "checkpoints" / (path.name[:-8] + ".pkl")).read_bytes()
        check_probes("end", saved)
        restored = sum(p["when"] == "end" for p in probes)
    else:
        check_probes("end", pickle.dumps(learner))
    check_probes("after", pickle.dumps(learner))
    relations = learner.relations
    for t in TUPLES:
        for u in TUPLES:
            if t != u:
                bit = pair_bit(t, u)
                false_rules += bool(relations.yes & bit) and not family.requires(t, u)
                false_rules += bool(relations.no & bit) and family.requires(t, u)
    return dict(actions=actions, tasks=len(data["episodes"]) + len(probes),
                false_rules=int(false_rules), rules_written=written, restored=restored)


def main():
    files = sorted(RESULTS.glob("*.json.gz"))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(check_file, files, chunksize=2))
    report = {key: sum(r[key] for r in rows) for key in rows[0]}
    report.update(files=len(files), passed=len(files) == 864 and report["false_rules"] == 0)
    (RESULTS / "verify.json").write_text(json.dumps(report, indent=1) + "\n")
    print(report)


if __name__ == "__main__":
    main()
