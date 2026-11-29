import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"m7/{seed}")
        self.laws = []
        for _ in range(2):  # one entry per dial step
            weights = [rng.choice((1, 2, 3)) for _ in range(3)]
            constant = rng.randrange(4)
            position = rng.randrange(3)
            value = rng.randrange(4)
            old_extra, new_extra = rng.sample(range(4), 2)
            self.laws.append((weights, constant, position, value, (old_extra, new_extra)))

    def right(self, changed, step, attrs):
        weights, constant, position, value, extras = self.laws[step]
        total = sum(w * a for w, a in zip(weights, attrs)) + constant
        if attrs[position] == value:
            total += extras[1 if changed else 0]
        return total % 4

    def requires(self, target, other):
        return (1 <= sum(target) - sum(other) <= 2 and (target[2] + other[2]) % 4 == 1)

    def locks(self, finished, other):
        return (finished[0] - other[0] == 2)
