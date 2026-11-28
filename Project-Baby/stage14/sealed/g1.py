"""Sealed world family g1."""
from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"g1-family-{seed}")
        self.fixed = rng.randrange(3)
        self.free = [i for i in range(3) if i != self.fixed]
        self.down = {i: rng.choice((True, False)) for i in self.free}
        self.p, self.q = rng.sample(range(3), 2)
        self.v = rng.randrange(4)

    def right(self, changed, step, attrs):
        base = attrs[self.p] if step == 0 else attrs[self.q]
        if changed and attrs[self.fixed] == self.v:
            base = (base + 1) % 4
        return base

    def requires(self, target, other):
        if other[self.fixed] != target[self.fixed]:
            return False
        diffs = [i for i in self.free if other[i] != target[i]]
        if len(diffs) != 1:
            return False
        i = diffs[0]
        step = -1 if self.down[i] else 1
        return other[i] == target[i] + step
