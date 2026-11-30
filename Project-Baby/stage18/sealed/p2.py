from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"p2/{seed}")
        self.a, self.b, self.c = rng.sample(range(3), 3)
        self.table = [rng.sample(range(4), 4) for _ in range(2)]
        self.coef = [(rng.choice((1, 3)), rng.choice((1, 2, 3))) for _ in range(2)]
        self.moved = rng.randrange(4)
        self.shift = [rng.choice((1, 2, 3)) for _ in range(2)]

    def right(self, changed, step, attrs):
        key = attrs[self.a]
        k_b, k_c = self.coef[step]
        total = self.table[step][key] + k_b * attrs[self.b] + k_c * attrs[self.c]
        if changed and key == self.moved:
            total += self.shift[step]
        return total % 4

    def requires(self, target, other):
        rise = (target[self.a] - target[self.b]) - (other[self.a] - other[self.b])
        return rise == 1 and 1 <= target[self.c] + other[self.c] <= 4

    def locks(self, finished, other):
        rise = (finished[self.a] - finished[self.b]) - (other[self.a] - other[self.b])
        return 0 <= rise <= 1 and finished[self.c] - other[self.c] in (1, 3)
