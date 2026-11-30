import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q6/{seed}")
        self.p = rng.randrange(3)
        self.laws = []
        for _ in range(2):  # one entry per dial step
            key = rng.randrange(3)
            table = [rng.randrange(4) for _ in range(4)]
            weights = [rng.randrange(4) for _ in range(3)]
            weights[(key + 1) % 3] = rng.choice((1, 3))
            self.laws.append((key, table, weights))
        # the second law shifts the lookup for one value of the looked-up position
        self.moved = [rng.randrange(4) for _ in range(2)]
        self.shift = [rng.randrange(1, 4) for _ in range(2)]

    def right(self, changed, step, attrs):
        key, table, weights = self.laws[step]
        value = table[attrs[key]] + sum(w * a for w, a in zip(weights, attrs))
        if changed and attrs[key] == self.moved[step]:
            value += self.shift[step]
        return value % 4

    def requires(self, target, other):
        rise = sum(target) - sum(other)
        gap = target[self.p] - other[self.p]
        return 1 <= rise <= 3 and -1 <= gap <= 1

    def locks(self, finished, other):
        rise = sum(finished) - sum(other)
        q = (self.p + 1) % 3
        gap = finished[q] - other[q]
        return -1 <= rise <= 1 and 2 <= gap <= 3
