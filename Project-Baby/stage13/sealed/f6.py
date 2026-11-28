"""Sealed family 6."""
from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"stage13-f6-{seed}")
        roles = [0, 1, 2]
        rng.shuffle(roles)
        self.x, self.y, self.mark = roles
        self.home = (rng.choice((0, 3)), rng.choice((0, 3)))
        codes = list(range(4))
        rng.shuffle(codes)
        self.codes = codes
        a, b = rng.sample(range(4), 2)
        swapped = list(codes)
        swapped[a], swapped[b] = codes[b], codes[a]
        self.swapped = swapped

    def _dist(self, t):
        return abs(t[self.x] - self.home[0]) + abs(t[self.y] - self.home[1])

    def right(self, changed, step, attrs):
        if step == 0:
            table = self.swapped if changed else self.codes
            return table[attrs[self.mark]]
        return self._dist(attrs) % 4

    def requires(self, target, other):
        step = abs(target[self.x] - other[self.x]) + abs(target[self.y] - other[self.y])
        return step == 1 and self._dist(other) == self._dist(target) - 1
