"""Lock rules for already used worlds, for development only. Fresh worlds bring their own.

Each is at most two conditions on signed sums of the two targets' values, drawn per world and seed,
kept if it locks between 3% and 12% of ordered pairs and the world then supports every task
(tasks.supports). That check looks only at the rules.
"""
from functools import lru_cache
from random import Random

from stage11.env import TUPLES
from stage17.explore import family
from stage17.tasks import supports

PAIRS = [(a, b) for a in TUPLES for b in TUPLES if a != b]


def draw(rng):
    tests = []
    for _ in range(2):
        weights = [0] * 6
        for k in rng.sample(range(6), rng.choice((1, 2, 2, 3))):
            weights[k] = rng.choice((1, -1))
        form = rng.choice(("equal", "residue", "range"))
        values = [sum(w * v for w, v in zip(weights, a + b)) for a, b in rng.sample(PAIRS, 200)]
        seed = rng.choice(values)
        if form == "equal":
            accept = {seed}
        elif form == "residue":
            accept = {v for v in range(-18, 19) if v % 4 == seed % 4}
        else:
            accept = set(range(seed, seed + 3))
        tests.append((weights, accept))
    return lambda a, b: all(sum(w * v for w, v in zip(ws, a + b)) in ok for ws, ok in tests)


class Locked:
    """A used world with a development lock rule added."""
    def __init__(self, rules, locks):
        self.right, self.requires, self.locks = rules.right, rules.requires, locks


@lru_cache(maxsize=None)
def locked(name, seed, limit=4000):
    """The world with its development lock rule, or None if `limit` draws give none."""
    rules = family(name, seed)
    rng = Random(f"dev-locks/{name}/{seed}")
    for _ in range(limit):
        candidate = draw(rng)
        share = sum(candidate(a, b) for a, b in PAIRS) / len(PAIRS)
        if 0.03 <= share <= 0.12:
            made = Locked(rules, candidate)
            if supports(made, Random(f"dev-support/{name}/{seed}")):
                return made
    return None
