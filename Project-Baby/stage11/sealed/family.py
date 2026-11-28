"""Sealed world family. Do not read if you are the learner's author."""
from random import Random


class Sealed:
    def __init__(self, seed):
        rng = Random(f"stage11-sealed-family-{seed}")
        # choice law
        self.p, self.q, self.r = rng.sample(range(3), 3)
        self.mult = rng.choice((1, 3))
        self.step_shift = rng.choice((1, 2, 3))
        self.base = rng.randrange(4)
        self.flip = rng.choice((1, 2, 3))
        # prerequisite law
        self.a, self.b, self.c = rng.sample(range(3), 3)
        self.off = rng.choice((1, 2, 3))

    def right(self, changed, step, attrs):
        x = (attrs[self.p] + self.mult * attrs[self.q]
             + self.step_shift * step + self.base) % 4
        if changed and attrs[self.r] == attrs[self.p]:
            x = (x + self.flip) % 4
        return x

    def _level(self, t):
        return t[self.a] + t[self.b]

    def requires(self, target, other):
        return (self._level(other) == self._level(target) - 1
                and other[self.c] == (target[self.c] + self.off) % 4)
