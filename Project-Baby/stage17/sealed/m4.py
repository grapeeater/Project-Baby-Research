import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"m4/{seed}")
        self.multiples = [[rng.randrange(4) for _ in range(3)] for _ in range(2)]
        for row in self.multiples:
            row[rng.randrange(3)] = rng.choice((1, 3))
        self.constant = [rng.randrange(4) for _ in range(2)]
        self.extra = [rng.choice((1, 2, 3)) for _ in range(2)]

    def right(self, changed, step, attrs):
        value = self.constant[step] + sum(m * v for m, v in zip(self.multiples[step], attrs))
        a, b, c = attrs
        special = (b == c) if changed else (a == b)
        if special:
            value += self.extra[step]
        return value % 4

    def requires(self, target, other):
        drop = (other[1] + other[2]) - (target[1] + target[2])
        return 1 <= drop <= 2 and target[0] + other[0] in (2, 3, 4)

    def locks(self, finished, other):
        lead = (finished[1] + finished[2]) - (other[1] + other[2])
        return -2 <= lead <= 0 and finished[0] - other[0] in (-3, -1, 2)
