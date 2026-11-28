"""The two families written by the implementation session."""
from random import Random


class Alpha:
    """Choice: one attribute. Prerequisite: same value on one attribute, total one lower."""
    def __init__(self, seed):
        rng = Random(f"alpha/{seed}")
        self.k = (rng.randrange(3), rng.randrange(3))
        self.table = [rng.sample(range(4), 4) for _ in range(2)]
        self.q = rng.randrange(3)
        self.step = rng.randrange(2)
        self.swap = rng.sample(range(4), 2)

    def right(self, changed, step, attrs):
        value = attrs[self.k[step]]
        if changed and step == self.step and value in self.swap:
            value = self.swap[1 - self.swap.index(value)]
        return self.table[step][value]

    def requires(self, target, other):
        return other[self.q] == target[self.q] and sum(target) - sum(other) == 1


class Beta:
    """Choice: one attribute's table plus another attribute. Prerequisite: differs in exactly
    one attribute, which is one step further along a hidden direction."""
    def __init__(self, seed):
        rng = Random(f"beta/{seed}")
        self.k, self.m = rng.sample(range(3), 2)
        self.table = [rng.sample(range(4), 4) for _ in range(2)]
        self.sign = rng.choice((1, -1))
        self.step = rng.randrange(2)
        self.value = rng.randrange(4)

    def right(self, changed, step, attrs):
        shift = 1 if changed and step == self.step and attrs[self.k] == self.value else 0
        return (self.table[step][attrs[self.k]] + attrs[self.m] + shift) % 4

    def requires(self, target, other):
        differences = [a - b for a, b in zip(target, other) if a != b]
        return differences == [self.sign]
