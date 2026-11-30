import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q1/{seed}")
        self.p, self.q, self.r = rng.sample(range(3), 3)
        self.laws = []
        for _ in range(2):  # one entry per dial step
            weights = tuple(rng.randrange(4) for _ in range(3))
            while not any(w % 2 for w in weights):
                weights = tuple(rng.randrange(4) for _ in range(3))
            constant = rng.randrange(4)
            position = rng.randrange(3)
            value = rng.randrange(4)
            extra = rng.randrange(1, 4)
            # the second law moves the extra amount and nudges when it applies
            other_extra = rng.choice([e for e in range(4) if e != extra])
            self.laws.append((weights, constant, position, value, extra, other_extra))

    def right(self, changed, step, attrs):
        weights, constant, position, value, extra, other_extra = self.laws[step]
        total = sum(w * a for w, a in zip(weights, attrs)) + constant
        if attrs[position] == value:
            total += other_extra if changed else extra
        elif changed and attrs[position] == (value + 2) % 4:
            total += 2
        return total % 4

    def requires(self, target, other):
        p, q, r = self.p, self.q, self.r
        rise = target[p] + target[q] - other[p] - other[q]
        mix = target[r] + other[p]
        return 1 <= rise <= 3 and 2 <= mix <= 5

    def locks(self, finished, other):
        p, q, r = self.p, self.q, self.r
        level = finished[p] + finished[q] - other[p] - other[q]
        cross = finished[p] + other[r]
        return -1 <= level <= 0 and cross in (0, 1)
