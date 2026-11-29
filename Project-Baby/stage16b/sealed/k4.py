import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"k4/{seed}")
        self.order = rng.sample(range(3), 3)
        self.low = rng.choice((2, 3))
        self.laws = []
        for _ in range(2):
            key = rng.randrange(3)
            table = [rng.randrange(4) for _ in range(4)]
            weights = [rng.randrange(4) for _ in range(3)]
            weights[key] = 0
            if not any(weights):
                weights[(key + 1) % 3] = rng.choice((1, 3))
            entry, shift = rng.randrange(4), rng.choice((1, 2, 3))
            self.laws.append((key, table, weights, entry, shift))

    def right(self, changed, step, attrs):
        key, table, weights, entry, shift = self.laws[step]
        total = table[attrs[key]] + sum(w * x for w, x in zip(weights, attrs))
        if changed and attrs[key] == entry:
            total += shift
        return total % 4

    def requires(self, target, other):
        a, b, c = self.order
        rise = (other[a] - other[b]) - (target[a] - target[b])
        near = self.low <= other[c] + target[c] <= self.low + 2
        return 1 <= rise <= 2 and near
