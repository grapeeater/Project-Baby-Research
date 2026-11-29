import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"m3/{seed}")
        self.tables = [[[rng.randrange(4) for _ in range(4)] for _ in range(4)] for _ in range(2)]
        self.weights = [rng.choice((1, 3)) for _ in range(2)]
        cells = [(x, y) for x in range(4) for y in range(4)]
        self.shifted = [set(rng.sample(cells, 5)) for _ in range(2)]
        self.shift = [rng.choice((1, 2, 3)) for _ in range(2)]

    def right(self, changed, step, attrs):
        a, b, c = attrs
        value = self.tables[step][a][c] + self.weights[step] * b
        if changed and (a, c) in self.shifted[step]:
            value += self.shift[step]
        return value % 4

    def requires(self, target, other):
        rise = sum(target) - sum(other)
        return 1 <= rise <= 2 and 0 <= target[2] - other[2] <= 1

    def locks(self, finished, other):
        lead = sum(finished) - sum(other)
        return 0 <= lead <= 2 and (finished[0] + other[1]) % 4 == 1
