import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q5/{seed}")

        # prerequisites: a slightly "bigger" target that is close on one position
        self.reach = 3
        self.near = rng.randrange(3)

        # locks: totals fairly close, but ahead on another position
        self.lead = (self.near + rng.choice((1, 2))) % 3

        # choices, one law per dial step
        self.laws = []
        for _ in range(2):
            weights = tuple(rng.choice((1, 2, 3)) for _ in range(3))
            const = rng.randrange(4)
            extra = rng.choice((1, 2, 3))
            pos = rng.randrange(3)
            value = rng.randrange(4)
            pair = rng.sample(range(3), 2)
            self.laws.append((weights, const, extra, pos, value, tuple(pair)))

    def right(self, changed, step, attrs):
        weights, const, extra, pos, value, (i, j) = self.laws[step]
        total = const + sum(w * a for w, a in zip(weights, attrs))
        # first law: bonus for a particular value; second law: bonus for a matching pair
        bonus = attrs[i] == attrs[j] if changed else attrs[pos] == value
        if bonus:
            total += extra
        return total % 4

    def requires(self, target, other):
        gap = sum(target) - sum(other)
        near = target[self.near] - other[self.near]
        return 1 <= gap <= self.reach and -1 <= near <= 1

    def locks(self, finished, other):
        gap = sum(finished) - sum(other)
        ahead = finished[self.lead] - other[self.lead]
        return -1 <= gap <= 1 and 2 <= ahead <= 3
