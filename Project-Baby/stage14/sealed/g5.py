"""Sealed world family g5."""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"stage14-g5-{seed}")
        order = [0, 1, 2]
        rng.shuffle(order)
        self.group, self.major, self.minor = order
        self.o0 = rng.randrange(4)
        self.o1 = rng.randrange(4)
        self.special = rng.randrange(4)
        self.shift = rng.choice((1, 2, 3))

    def _slot(self, attrs):
        return 4 * attrs[self.major] + attrs[self.minor]

    def right(self, changed, step, attrs):
        if step == 0:
            value = (attrs[self.minor] + self.o0) % 4
        else:
            value = (attrs[self.major] + self.o1) % 4
        if changed and attrs[self.group] == self.special:
            value = (value + self.shift) % 4
        return value

    def requires(self, target, other):
        if target[self.group] != other[self.group]:
            return False
        return self._slot(other) == self._slot(target) - 1
