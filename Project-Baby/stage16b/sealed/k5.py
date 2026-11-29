"""Hidden-rule world k5."""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"k5/{seed}")
        # prerequisite rule: two positions are summed, the remaining one is compared
        self.rest = rng.randrange(3)
        self.pair = tuple(i for i in range(3) if i != self.rest)
        # choice rule: per dial step, a lookup on two positions plus a multiple of the third
        self.steps = []
        for _ in range(2):
            order = rng.sample(range(3), 3)
            table = tuple(tuple(rng.randrange(4) for _ in range(4)) for _ in range(4))
            self.steps.append((order[0], order[1], order[2], table,
                               rng.choice((1, 2, 3)), rng.randrange(4), rng.choice((1, 2, 3))))

    def right(self, changed, step, attrs):
        p, q, r, table, weight, row, shift = self.steps[step]
        value = table[attrs[p]][attrs[q]] + weight * attrs[r]
        if changed and attrs[p] == row:
            value += shift      # the second law alters one row of the lookup
        return value % 4

    def requires(self, target, other):
        i, j = self.pair
        k = self.rest
        return ((other[i] + other[j]) - (target[i] + target[j]) == 1
                and -1 <= other[k] - target[k] <= 1)
