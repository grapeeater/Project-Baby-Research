import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q7/{seed}")
        # prerequisites
        self.main = rng.sample(range(3), 3)
        self.gap = (1, 2)
        self.allowed = rng.choice(((0, 1, 3), (0, 2, 3), (1, 2, 3)))
        # choices: one entry per dial step
        self.laws = []
        for _ in range(2):
            weights = tuple(rng.choice((1, 2, 3)) for _ in range(3))
            constant = rng.randrange(4)
            where = rng.randrange(3)
            value = rng.randrange(4)
            extra, other_extra = rng.sample((1, 2, 3), 2)
            self.laws.append((weights, constant, where, value, extra, other_extra))

    def right(self, changed, step, attrs):
        weights, constant, where, value, extra, other_extra = self.laws[step]
        total = constant + sum(w * a for w, a in zip(weights, attrs))
        if attrs[where] == value:
            total += other_extra if changed else extra
        return total % 4

    def requires(self, target, other):
        i, j, k = self.main
        rise = target[i] + target[j] - other[i] - other[j]
        mix = (target[k] + other[i]) % 4
        return self.gap[0] <= rise <= self.gap[1] and mix in self.allowed

    def locks(self, finished, other):
        i, j, k = self.main
        level = finished[i] + finished[j] - other[i] - other[j]
        back = (other[k] + finished[i]) % 4
        missing = 6 - sum(self.allowed)
        return level == 0 and back == missing
