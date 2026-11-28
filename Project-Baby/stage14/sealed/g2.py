"""Sealed world family g2."""
from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"g2-family-{seed}")
        self.hi, self.lo, self.rest = rng.sample(range(3), 3)
        self.gap = rng.choice((2, 3))
        self.a, self.b = rng.sample(range(3), 2)
        self.shift = rng.randrange(1, 4)
        self.odd = rng.choice((0, 1))

    def number(self, attrs):
        return 4 * attrs[self.hi] + attrs[self.lo]

    def right(self, changed, step, attrs):
        base = (attrs[self.a] + attrs[self.b] + step * self.shift) % 4
        if changed and step == 1 and attrs[self.rest] % 2 == self.odd:
            base = 3 - base
        return base

    def requires(self, target, other):
        return self.number(other) == self.number(target) - self.gap
