import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"m6/{seed}")
        self.x, self.y, self.z = rng.sample(range(3), 3)
        self.table = [[rng.randrange(4) for _ in range(4)] for _ in range(2)]
        self.coef = [[rng.randrange(4) for _ in range(3)] for _ in range(2)]
        self.spot = [rng.randrange(4) for _ in range(2)]
        self.shift = [rng.randrange(1, 4) for _ in range(2)]

    def right(self, changed, step, attrs):
        key = attrs[self.x]
        total = self.table[step][key] + sum(c * a for c, a in zip(self.coef[step], attrs))
        if changed and key == self.spot[step]:
            total += self.shift[step]
        return total % 4

    def requires(self, target, other):
        rise = sum(target) - sum(other)
        return rise in (1, 3) and 0 <= target[self.x] - other[self.x] <= 1

    def locks(self, finished, other):
        return finished[self.y] == other[self.y] and (finished[self.x] - other[self.x]) % 4 == 1
