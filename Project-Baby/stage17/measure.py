"""Stage XVII measurements: one lifetime of ordinary training in a world with locks, then frozen
tests. Arms: child, previous (Stage XVI, both only given sight of locks) and new. Two controls are
tested alongside new: `unlearned`, the new learner after training with her lock knowledge removed,
and `untrained`, the same planner with nothing learned.

`free_long` and `free_setback` are the same world with locks switched off. `curve` repeats the two
lock-dependent tests on the new learner part way through training.
"""
import time
from collections import Counter
from copy import copy, deepcopy
from random import Random

import numpy as np

from stage11.env import MAX_ACTIONS, SLACK, TOP
from stage12 import study as xii
from stage13.learner import Tiered
from stage17 import tasks
from stage17.learner import Child, Planning, Previous
from stage17.world import Episode, Lockless, false_locks, needed, run_episode, shortest

ARMS = dict(child=Child, previous=Previous, new=Planning)
TRAINING = 150
EACH = 20                      # test tasks of each kind per lifetime
KINDS = ("short", "long", "setback", "order_trap", "route_length", "route_trap", "look",
         "free_long", "free_setback")
CURVE_AT = (5, 20, 50)
CURVE_KINDS = ("order_trap", "route_trap")


def train(rules, name, seed, arm, at=()):
    learner = ARMS[arm]("baby")
    seen, false_rules, locked_goals, early = set(), 0, 0, {}
    for index in range(TRAINING):
        if index in at:
            early[index] = deepcopy(learner)
        scene = tasks.training(rules, Random(f"xvii-train/{name}/{seed}/{index}"))
        if scene is None:
            raise RuntimeError(f"No training scene for {name} {seed} {index}")
        level = learner.level(scene) if arm != "child" else None
        row = run_episode(learner, rules, scene, False, MAX_ACTIONS)
        if arm != "child":
            learner.finish(level, row["solved"], len(scene.targets))
        seen.add(tasks.key(rules, scene.targets, scene.goals[0]))
        false_rules += row["false_rules"]
        locked_goals += not row["solved"]
    return learner, seen, false_rules, locked_goals, early


def build(rules, name, seed, kind, index, seen):
    rng = Random(f"xvii-test/{name}/{seed}/{kind}/{index}")
    if kind == "short":
        return tasks.short(rules, rng, seen, index)
    if kind == "long":
        return tasks.long(rules, rng, 8 + index % 3)
    if kind == "setback":
        return tasks.long(rules, rng, 5 + index % 3, 3)
    if kind == "order_trap":
        return tasks.order_trap(rules, rng, seen)
    if kind == "route_length":
        return tasks.route_length(rules, rng)
    if kind == "route_trap":
        return tasks.route_trap(rules, rng)
    return tasks.look(rules, rng, index % 2 == 0)


def test_copy(learner):
    """Frozen: shares what was learned, which nothing can now change, with fresh episode state."""
    out = copy(learner)
    out.frozen = True
    return out


def plain(learner, rules, scene):
    row = run_episode(test_copy(learner), rules, scene, False, 0)
    return dict(success=row["success"], solved=row["solved"], used=row["used"],
                shortest=row["shortest"], slowest_s=row["slowest_s"])


def setback(learner, rules, scene, rng):
    """One completed needed target, not the goal, is reset once, unannounced. The redo costs two
    actions, so the allowance is shortest + SLACK + TOP."""
    mine = test_copy(learner)
    mine.start(scene)
    episode = Episode(rules, scene)
    need = needed(rules, scene.targets, scene.goals[0])
    trigger, hit = rng.randrange(1, len(need)), False
    for _ in range(shortest(rules, scene) + SLACK + TOP):
        before = tuple(episode.dials)
        action = mine.choose(before, frozenset(episode.locked))
        if action is None:
            break
        mine.observe(before, action, episode.step(action)[0])
        if episode.solved():
            break
        done = sorted(i for i in need if episode.dials[i] == TOP)
        if not hit and len(done) >= trigger:
            episode.dials[rng.choice(done)] = 0
            hit = True
    return dict(success=episode.solved(), hit=hit)


def route(learner, rules, scene, right_goal):
    mine = test_copy(learner)
    row = run_episode(mine, rules, scene, False, 40)
    episode = Episode(rules, scene)          # replay to see which goal was finished
    for target, choice, _ in row["log"]:
        episode.step((target, choice))
    finished = next((g for g in scene.goals if episode.dials[g] == TOP), None)
    best = TOP * len(needed(rules, scene.targets, right_goal))
    return dict(chosen=finished == right_goal, success=finished is not None
                and row["used"] <= best + SLACK, used=row["used"], shortest=best,
                slowest_s=row["slowest_s"])


def looking(learner, rules, task, depends):
    scene, h, k = task
    mine = test_copy(learner)
    hidden = tuple(None if i == k else v for i, v in enumerate(scene.targets[h]))
    shown = type(scene)(scene.targets[:h] + (hidden,) + scene.targets[h + 1:], scene.goals)
    clock = time.perf_counter()
    looked, assumed = mine.worth_looking(shown, h, k)
    deciding = time.perf_counter() - clock
    row = run_episode(mine, rules, scene, False, 0, view=scene if looked else assumed)
    return dict(depends=depends, looked=bool(looked), success=row["success"],
                slowest_s=max(deciding, row["slowest_s"]))


def test(tested, rules, name, seed, seen, kinds):
    results, short_of = {kind: [] for kind in KINDS}, Counter()
    for kind in kinds:
        if kind == "look" and not hasattr(tested, "worth_looking"):
            continue
        world = Lockless(rules) if kind.startswith("free_") else rules
        base = kind.removeprefix("free_")
        for index in range(EACH):
            made = build(world, name, seed, base, index, seen)
            if made is None:
                short_of[kind] += 1
            elif base in ("short", "long", "order_trap"):
                results[kind].append(plain(tested, world, made))
            elif base == "setback":
                results[kind].append(setback(tested, world, made,
                                             Random(f"xvii-reset/{name}/{seed}/{index}")))
            elif base == "look":
                results[kind].append(looking(tested, world, made, index % 2 == 0))
            else:
                results[kind].append(route(tested, world, *made))
    return results, dict(short_of)


def run(task, rules_for):
    name, seed, arm = task
    rules = rules_for(name, seed)
    learner, seen, false_rules, unfinished, early = train(
        rules, name, seed, arm, CURVE_AT if arm == "new" else ())
    learner.relations.tier()
    arms = [(arm, learner)]
    curve = {}
    if arm == "new":
        learner.locking.tier()
        wiped = test_copy(learner)
        wiped.locking = Tiered()
        arms += [("unlearned", wiped), ("untrained", ARMS[arm]("baby"))]
        for episodes, snapshot in early.items():
            results, _ = test(snapshot, rules, name, seed, seen, CURVE_KINDS)
            curve[episodes] = {k: mean(t["success"] for t in results[k]) for k in CURVE_KINDS}
    false_facts = xii.false_facts(rules, learner.relations)
    wrong_locks = false_locks(rules, learner.locking) if arm == "new" else 0
    out = []
    for label, tested in arms:
        results, not_built = test(tested, rules, name, seed, seen, KINDS)
        size = None
        if label == "new":
            from accounting import resident_bytes
            from stage12.learner import library_bytes
            from stage13.learner import term_bytes
            size = int(resident_bytes(tested) + library_bytes() + term_bytes())
        out.append(dict(family=name, seed=seed, arm=label, tests=results, not_built=not_built,
                        curve=curve if label == "new" else {}, false_rules=int(false_rules),
                        false_facts=int(false_facts), false_locks=int(wrong_locks),
                        locks_known=len(learner.locking.yes) if arm == "new" else 0,
                        unfinished_training=int(unfinished), bytes=size))
    return out


# ---- summaries -------------------------------------------------------------------------
def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else None


def lower_bound(differences):
    values = np.asarray(differences, float)
    picks = np.random.default_rng(80_000).integers(0, len(values), (10_000, len(values)))
    return float(np.percentile(values[picks].mean(1), 2.5))


def summarize(rows, judged):
    out = {}
    for arm in ("child", "previous", "new", "unlearned", "untrained"):
        mine = [r for r in rows if r["arm"] == arm and r["family"] in judged]
        if not mine:
            continue

        def every(kind):
            return [t for r in mine for t in r["tests"][kind]]

        solved = [t for kind in ("short", "long", "order_trap") for t in every(kind)
                  if t["solved"]]
        entry = dict(
            short=mean(t["success"] for t in every("short")),
            long=mean(t["success"] for t in every("long")),
            long_by_world={n: mean(t["success"] for r in mine if r["family"] == n
                                   for t in r["tests"]["long"]) for n in judged},
            setback=mean(t["success"] for t in every("setback") if t["hit"]),
            order_trap=mean(t["success"] for t in every("order_trap")),
            route_length=mean(t["chosen"] for t in every("route_length")),
            route_trap=mean(t["success"] for t in every("route_trap")),
            actions_ratio=mean(t["used"] / t["shortest"] for t in solved),
            slowest_s=max((t.get("slowest_s", 0) for r in mine for k in r["tests"]
                           for t in r["tests"][k]), default=0),
            free_long=mean(t["success"] for t in every("free_long")),
            free_long_by_world={n: mean(t["success"] for r in mine if r["family"] == n
                                        for t in r["tests"]["free_long"]) for n in judged},
            free_setback=mean(t["success"] for t in every("free_setback") if t["hit"]),
            curve={str(at): {k: mean(r["curve"][at][k] for r in mine if r["curve"])
                             for k in CURVE_KINDS} for at in CURVE_AT} if arm == "new" else None,
            counts={k: len(every(k)) for k in KINDS},
            not_built=sum(sum(r["not_built"].values()) for r in mine))
        looks = every("look")
        if looks:
            entry.update(
                bought_when_needed=mean(t["looked"] for t in looks if t["depends"]),
                bought_when_not=mean(t["looked"] for t in looks if not t["depends"]),
                look_success=mean(t["success"] for t in looks))
        out[arm] = entry
    return out


def gain(rows, judged, kind, over, field="success"):
    """Per-lifetime difference new minus `over` on one kind of task."""
    table = {(r["family"], r["seed"], r["arm"]): mean(t[field] for t in r["tests"][kind])
             for r in rows if r["family"] in judged}
    pairs = [(table[f, s, "new"], table[f, s, over]) for f, s, a in table if a == "new"
             and table[f, s, "new"] is not None and table[f, s, over] is not None]
    differences = [a - b for a, b in pairs]
    return dict(mean=mean(differences), low=lower_bound(differences))
