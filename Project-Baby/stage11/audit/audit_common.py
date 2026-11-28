"""Auditor's own helpers. Physics and scoring written independently of env.py/study.py/verify.py.

Only the hidden laws themselves (family.right / family.requires) are taken from the experiment,
because they define ground truth.
"""
import gzip
import json
import sys
from pathlib import Path

import numpy as np

AUDIT = Path(__file__).resolve().parent
STAGE = AUDIT.parent
ROOT = STAGE.parent
RESULTS = STAGE / "results"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FAMILIES = ("alpha", "beta", "sealed")
CONDITIONS = ("stable", "change", "alternate")
ARMS = ("baby", "blank", "conventional", "ablated")
SEEDS = tuple(range(40001, 40025))
ALL = [(a, b, c) for a in range(4) for b in range(4) for c in range(4)]


def make_family(name, seed):
    if name == "alpha":
        from stage11.families import Alpha
        return Alpha(seed)
    if name == "beta":
        from stage11.families import Beta
        return Beta(seed)
    from stage11.sealed.family import Sealed
    return Sealed(seed)


def load(name, condition, seed, arm):
    with gzip.open(RESULTS / f"{name}-{condition}-{seed}-{arm}.json.gz", "rt") as handle:
        return json.load(handle)


def law_b(condition, index):
    """Protocol table, written from PROTOCOL.md."""
    if condition == "stable":
        return False
    if condition == "change":
        return index >= 90
    if index < 60:
        return False
    if index < 120:
        return True
    block = (index - 120) // 10          # A B A B A B
    return block % 2 == 1


def prereqs(family, targets, i):
    return [j for j in range(len(targets)) if j != i and family.requires(targets[i], targets[j])]


def needed_indices(family, targets, goals):
    need, todo = set(goals), list(goals)
    while todo:
        i = todo.pop()
        for j in prereqs(family, targets, i):
            if j not in need:
                need.add(j)
                todo.append(j)
    return need


class World:
    """Independent physics."""
    def __init__(self, family, targets, goals, changed):
        self.family, self.targets, self.goals, self.changed = family, targets, goals, changed
        self.dials = [0] * len(targets)
        self.pre = [prereqs(family, targets, i) for i in range(len(targets))]

    def is_blocked(self, i):
        return any(self.dials[j] < 2 for j in self.pre[i])

    def act(self, i, choice):
        if self.dials[i] >= 2 or self.is_blocked(i):
            return False
        if choice != self.family.right(self.changed, self.dials[i], self.targets[i]):
            return False
        self.dials[i] += 1
        return True

    def done(self):
        return all(self.dials[g] == 2 for g in self.goals)

    def minimum(self):
        return 2 * len(needed_indices(self.family, self.targets, self.goals))


def rescore(family, row):
    """Replay a logged row. Returns dict(success, solved, shortest, mismatch, kinds of failed actions)."""
    targets = [tuple(t) for t in row["targets"]]
    world = World(family, targets, row["goals"], row["changed"])
    mismatch = 0
    blocked_fail = choice_fail = 0
    after_done = 0
    for i, choice, outcome in row["log"]:
        if world.done():
            after_done += 1
        was_blocked = world.is_blocked(i)
        ok = world.act(i, choice)
        mismatch += ok != bool(outcome)
        if not ok:
            if was_blocked:
                blocked_fail += 1
            else:
                choice_fail += 1
    shortest = world.minimum()
    solved = world.done()
    return dict(success=solved and len(row["log"]) <= shortest + 2, solved=solved,
                shortest=shortest, mismatch=mismatch + after_done, blocked_fail=blocked_fail,
                choice_fail=choice_fail, actions=len(row["log"]))


def boot(values, draws=10_000, seed=80_000):
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(values), size=(draws, len(values)))
    means = values[idx].mean(axis=1)
    return float(values.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))
