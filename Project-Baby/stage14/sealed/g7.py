"""Sealed world family g7. Standard library only; deterministic per seed."""
from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"g7-{seed}")
        order = rng.sample(range(3), 3)
        self.hi, self.lo, self.pick = order[0], order[1], order[2]
        self.offset = rng.randrange(4)

    def _key(self, attrs):
        return 4 * attrs[self.hi] + attrs[self.lo]

    def right(self, changed, step, attrs):
        choice = (attrs[self.pick] + step + self.offset) % 4
        if changed and attrs[self.pick] == 0:
            choice = (choice + 2) % 4
        return choice

    def requires(self, target, other):
        return self._key(other) == self._key(target) - 1
