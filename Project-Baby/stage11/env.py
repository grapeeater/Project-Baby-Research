"""Generic Stage XI world: a family supplies two hidden rules, everything else is shared.

A family is a class with
    __init__(self, seed)
    right(self, changed: bool, step: int, attrs: tuple) -> int in 0..3
    requires(self, target: tuple, other: tuple) -> bool     (other must be complete first)
`attrs` is a tuple of three visible values, each 0..3. Rules are pure functions.
"""
from dataclasses import dataclass
from itertools import product
from random import Random

TUPLES = tuple(product(range(4), repeat=3))
TOP = 2
SLACK = 2
MAX_ACTIONS = 80


@dataclass(frozen=True)
class Scene:
    targets: tuple      # attribute tuples
    goals: tuple


def closure(family, targets, goals):
    """Indices that must be completed to complete the goals."""
    needed = set(goals)
    stack = list(goals)
    while stack:
        i = stack.pop()
        for j, other in enumerate(targets):
            if j != i and j not in needed and family.requires(targets[i], other):
                needed.add(j)
                stack.append(j)
    return needed


def build_scene(family, rng, depth, distractors=2, trap=False, allowed=None):
    """A scene whose single goal needs exactly `depth` targets, or None."""
    pool = list(TUPLES if allowed is None else allowed)
    for _ in range(400):
        chain = [rng.choice(pool)]
        while len(chain) < depth:
            options = [t for t in pool if t not in chain and family.requires(chain[-1], t)]
            if not options:
                break
            chain.append(rng.choice(options))
        if len(chain) < depth:
            continue
        targets = list(chain)
        for _ in range(60):
            if len(targets) >= depth + distractors:
                break
            extra = rng.choice(pool)
            if extra in targets:
                continue
            # a trap looks like a needed target (two shared values) but is not needed
            if trap and len(targets) == depth and not any(
                    sum(a == b for a, b in zip(extra, t)) >= 2 for t in chain):
                continue
            if len(closure(family, targets + [extra], (0,))) == depth:
                targets.append(extra)
        if len(targets) < depth + distractors or len(closure(family, targets, (0,))) != depth:
            continue
        order = rng.sample(range(len(targets)), len(targets))
        return Scene(tuple(targets[i] for i in order), (order.index(0),))
    return None


class Episode:
    def __init__(self, family, scene, changed):
        self.family, self.scene, self.changed = family, scene, changed
        self.dials = [0] * len(scene.targets)

    def blocked(self, i):
        targets = self.scene.targets
        return any(j != i and self.dials[j] < TOP and self.family.requires(targets[i], other)
                   for j, other in enumerate(targets))

    def step(self, action):
        """action = (target index, choice 0..3). True if the dial advanced."""
        i, choice = action
        if not 0 <= choice < 4:
            raise ValueError("Unknown choice")
        dial = self.dials[i]
        ok = (dial < TOP and not self.blocked(i)
              and choice == self.family.right(self.changed, dial, self.scene.targets[i]))
        if ok:
            self.dials[i] += 1
        return ok

    def solved(self):
        return all(self.dials[g] == TOP for g in self.scene.goals)

    def shortest(self):
        return TOP * len(closure(self.family, self.scene.targets, self.scene.goals))


def check_family(cls, seeds):
    """Interface requirements every family must meet. Returns a list of problems."""
    problems = []
    for seed in seeds:
        family = cls(seed)
        edges = {t: [u for u in TUPLES if u != t and family.requires(t, u)] for t in TUPLES}
        if any(family.requires(t, t) for t in TUPLES):
            problems.append(f"{seed}: a target requires itself")
        state, longest = {}, {}

        def visit(t):
            if state.get(t) == 1:
                raise ValueError("cycle")
            if t not in longest:
                state[t] = 1
                longest[t] = 1 + max((visit(u) for u in edges[t]), default=0)
                state[t] = 2
            return longest[t]

        try:
            for t in TUPLES:
                visit(t)
        except ValueError:
            problems.append(f"{seed}: prerequisites contain a cycle")
            continue
        if max(longest.values()) < 5:
            problems.append(f"{seed}: no chain of five targets")
        density = sum(map(len, edges.values())) / (64 * 63)
        if not 0.01 <= density <= 0.35:
            problems.append(f"{seed}: {density:.3f} of ordered pairs are prerequisites")
        pairs = [(s, t) for s in range(TOP) for t in TUPLES]
        values = [family.right(c, s, t) for c in (False, True) for s, t in pairs]
        if any(v not in (0, 1, 2, 3) for v in values):
            problems.append(f"{seed}: choices must be 0..3")
        changed = [family.right(False, s, t) != family.right(True, s, t) for s, t in pairs]
        if not 0.1 <= sum(changed) / len(changed) <= 0.5:
            problems.append(f"{seed}: the change alters {sum(changed)}/{len(changed)} choices")
        rng = Random(seed)
        for depth in (1, 2, 3, 4, 5):
            for trap in (False, True):
                if build_scene(family, rng, depth, trap=trap) is None:
                    problems.append(f"{seed}: cannot build depth {depth} trap={trap}")
    return problems
