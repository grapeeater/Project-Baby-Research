import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"m8/{seed}")
        self.laws = []
        for _ in range(2):  # one entry per dial step
            table = [[rng.randrange(4) for _ in range(4)] for _ in range(4)]
            weights = [rng.randrange(4) for _ in range(3)]
            row = rng.randrange(4)
            shift = rng.choice((1, 2, 3))
            self.laws.append((table, weights, row, shift))

    def right(self, changed, step, attrs):
        table, weights, row, shift = self.laws[step]
        total = table[attrs[0]][attrs[2]] + sum(w * a for w, a in zip(weights, attrs))
        if changed and attrs[0] == row:  # the second law rewrites one row of the lookup
            total += shift
        return total % 4

    def requires(self, target, other):
        return (1 <= sum(target) - sum(other) <= 2 and target[0] - other[0] in (-3, 0, 1))

    def locks(self, finished, other):
        return (finished[1] - other[1] == 2)
