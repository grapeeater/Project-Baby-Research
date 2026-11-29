import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"k1/{seed}")
        order = rng.sample(range(3), 3)
        self.pair = (order[0], order[1])
        self.third = order[2]
        self.key = [rng.randrange(3) for _ in range(2)]
        self.tables = [rng.sample(range(4), 4) for _ in range(2)]
        self.weights = [[rng.randrange(4) for _ in range(3)] for _ in range(2)]
        self.swap = [rng.sample(range(4), 2) for _ in range(2)]

    def right(self, changed, step, attrs):
        table = list(self.tables[step])
        if changed:
            i, j = self.swap[step]
            table[i], table[j] = table[j], table[i]
        total = table[attrs[self.key[step]]]
        total += sum(w * v for w, v in zip(self.weights[step], attrs))
        return total % 4

    def requires(self, target, other):
        a, b = self.pair
        c = self.third
        one_higher = target[a] + target[b] - other[a] - other[b] == 1
        close = -1 <= target[c] - other[c] <= 1
        return one_higher and close
