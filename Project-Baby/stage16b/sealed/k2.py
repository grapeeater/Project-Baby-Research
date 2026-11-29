import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"k2/{seed}")
        self.anchor = rng.randrange(3)
        self.weights = [[rng.randrange(4) for _ in range(3)] for _ in range(2)]
        self.constant = [rng.randrange(4) for _ in range(2)]
        self.spot = [rng.randrange(3) for _ in range(2)]
        self.value = [rng.randrange(4) for _ in range(2)]
        self.extra = [rng.randrange(1, 4) for _ in range(2)]
        self.shift = [rng.randrange(1, 4) for _ in range(2)]

    def right(self, changed, step, attrs):
        total = self.constant[step]
        total += sum(w * v for w, v in zip(self.weights[step], attrs))
        if attrs[self.spot[step]] == self.value[step]:
            extra = self.extra[step]
            if changed:
                extra += self.shift[step]
            total += extra
        return total % 4

    def requires(self, target, other):
        gap = sum(target) - sum(other)
        return 1 <= gap <= 2 and target[self.anchor] == other[self.anchor]
