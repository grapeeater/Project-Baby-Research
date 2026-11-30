import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q11/{seed}")
        self.p, self.q, self.r = rng.sample(range(3), 3)
        self.base = (rng.randrange(4), rng.randrange(4))
        self.bonus = (rng.choice((1, 2, 3)), rng.choice((1, 2, 3)))

    def right(self, changed, step, attrs):
        x, y, z = attrs[self.p], attrs[self.q], attrs[self.r]
        if step == 0:
            value = x + 2 * y + z + self.base[0]
            hit = (x == z) if changed else (y == z)
            extra = self.bonus[0]
        else:
            value = 3 * x + y + z + self.base[1]
            hit = z == (3 if changed else 0)
            extra = self.bonus[1]
        return (value + (extra if hit else 0)) % 4

    def requires(self, target, other):
        p, q, r = self.p, self.q, self.r
        rise = target[p] + target[q] - other[p] - other[q]
        mix = target[r] + other[p]
        return 1 <= rise <= 2 and mix in (1, 2, 4, 5)

    def locks(self, finished, other):
        p, q, r = self.p, self.q, self.r
        diff = finished[p] + finished[q] - other[p] - other[q]
        lead = finished[r] - other[q]
        return 0 <= diff <= 1 and 2 <= lead <= 3
