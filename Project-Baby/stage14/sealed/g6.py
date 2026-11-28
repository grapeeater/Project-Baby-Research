"""Sealed world family g6."""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"stage14-g6-{seed}")
        self.priority = [0, 1, 2]
        rng.shuffle(self.priority)
        pair = [0, 1, 2]
        rng.shuffle(pair)
        self.i, self.j, self.k = pair
        self.o0 = rng.randrange(4)
        self.o1 = rng.randrange(4)
        self.watch = rng.randrange(3)
        self.high = rng.choice((True, False))

    def _parent(self, t):
        top = max(t)
        if top == 0:
            return None
        for a in self.priority:
            if t[a] == top:
                p = list(t)
                p[a] -= 1
                return tuple(p)

    def right(self, changed, step, attrs):
        if step == 0:
            return (attrs[self.i] + attrs[self.j] + self.o0) % 4
        value = (self.o1 - attrs[self.k]) % 4
        if changed and (attrs[self.watch] >= 2) == self.high:
            value = (value + 1) % 4
        return value

    def requires(self, target, other):
        return self._parent(tuple(target)) == tuple(other)
