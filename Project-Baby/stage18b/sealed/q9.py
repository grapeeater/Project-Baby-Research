import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q9/{seed}")

        # prerequisites and locks
        self.signs = [1, 1, 1]
        self.signs[rng.randrange(3)] = -1
        self.near, self.order = rng.sample(range(3), 2)
        self.reach = 2

        # choices: one set of weights per dial step
        self.weights = [tuple(rng.choice((1, 2, 3)) for _ in range(3)) for _ in range(2)]
        self.base = [rng.randrange(4) for _ in range(2)]
        self.pair = [tuple(rng.sample(range(3), 2)) for _ in range(2)]
        self.extra = [rng.choice((1, 2, 3)) for _ in range(2)]
        self.new_extra = [(e + rng.choice((1, 2, 3))) % 4 for e in self.extra]

    def _level(self, attrs):
        return sum(s * v for s, v in zip(self.signs, attrs))

    def right(self, changed, step, attrs):
        value = self.base[step] + sum(w * v for w, v in zip(self.weights[step], attrs))
        i, j = self.pair[step]
        if attrs[i] == attrs[j]:
            value += self.new_extra[step] if changed else self.extra[step]
        return value % 4

    def requires(self, target, other):
        rise = self._level(target) - self._level(other)
        mix = target[self.near] + other[self.order]
        return 1 <= rise <= self.reach and mix in (2, 3, 4)

    def locks(self, finished, other):
        rise = self._level(finished) - self._level(other)
        apart = other[self.near] + finished[self.order]
        return -1 <= rise <= 0 and apart in (0, 5, 6)
