from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"k7/{seed}")
        self.first, self.second, self.third = rng.sample(range(3), 3)
        self.key = rng.randrange(3)
        self.laws = []
        for _ in range(2):
            table = [rng.randrange(4) for _ in range(4)]
            weights = [rng.randrange(4) for _ in range(3)]
            weights[(self.key + 1) % 3] = rng.choice((1, 3))
            moved = list(table)
            entry = rng.randrange(4)
            moved[entry] = (moved[entry] + rng.randrange(1, 4)) % 4
            self.laws.append((table, moved, weights))

    def right(self, changed, step, attrs):
        table, moved, weights = self.laws[step]
        lookup = moved if changed else table
        return (lookup[attrs[self.key]] + sum(w * v for w, v in zip(weights, attrs))) % 4

    def requires(self, target, other):
        a, b, c = self.first, self.second, self.third
        one_step = target[a] + target[b] - other[a] - other[b] == 1
        close = -1 <= target[c] - other[c] <= 1
        return one_step and close
