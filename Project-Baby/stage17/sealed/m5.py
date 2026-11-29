import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"m5/{seed}")
        self.p, self.q, self.r = rng.sample(range(3), 3)
        self.coef = [[rng.randrange(4) for _ in range(3)] for _ in range(2)]
        self.base = [rng.randrange(4) for _ in range(2)]
        self.value = [rng.randrange(4) for _ in range(2)]
        self.extra = [rng.randrange(1, 4) for _ in range(2)]
        self.shift = [rng.randrange(1, 4) for _ in range(2)]

    def right(self, changed, step, attrs):
        total = sum(c * a for c, a in zip(self.coef[step], attrs)) + self.base[step]
        if attrs[self.p] == self.value[step]:
            total += self.extra[step]
            if changed:
                total += self.shift[step]
        return total % 4

    def requires(self, target, other):
        drop = sum(target) - sum(other)
        gap = target[self.p] - other[self.p]
        return 1 <= drop <= 2 and 0 <= gap <= 2

    def locks(self, finished, other):
        same = finished[self.q] - other[self.q] == 0
        above = 1 <= finished[self.r] - other[self.r] <= 3
        return same and above
