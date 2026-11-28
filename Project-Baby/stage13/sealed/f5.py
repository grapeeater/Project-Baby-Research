"""Sealed family 5."""
from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"stage13-f5-{seed}")
        roles = [0, 1, 2]
        rng.shuffle(roles)
        self.hi, self.lo, self.grp = roles
        self.direction = rng.choice((1, -1))
        self.k0 = rng.randrange(4)
        self.k1 = rng.randrange(4)
        self.shifted = frozenset(rng.sample(range(4), 2))
        self.shift = rng.choice((1, 2, 3))

    def _time(self, t):
        return 4 * t[self.hi] + t[self.lo]

    def right(self, changed, step, attrs):
        if step == 0:
            return (attrs[self.lo] + self.k0) % 4
        value = (attrs[self.hi] + self.k1) % 4
        if changed and attrs[self.grp] in self.shifted:
            value = (value + self.shift) % 4
        return value

    def requires(self, target, other):
        if target[self.grp] != other[self.grp]:
            return False
        return self._time(other) == self._time(target) - self.direction
