"""Sealed world family g8. Standard library only; deterministic per seed."""
from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"g8-{seed}")
        self.mul = rng.choice((1, 3))
        self.stride = rng.choice((1, 2, 3))
        self.offset = rng.randrange(4)

    def right(self, changed, step, attrs):
        choice = (self.mul * sum(attrs) + self.stride * step + self.offset) % 4
        if changed and attrs[0] == attrs[1]:
            choice = (choice + 2) % 4
        return choice

    def requires(self, target, other):
        return sum(other) == sum(target) - 1
