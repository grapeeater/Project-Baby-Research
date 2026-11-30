from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"p3/{seed}")
        self.a, self.b, self.c = rng.sample(range(3), 3)
        self.coef = [rng.sample([1, 1, 2, 3], 3) for _ in range(2)]
        self.const = [rng.randrange(4) for _ in range(2)]
        self.where = [(rng.randrange(3), rng.randrange(4)) for _ in range(2)]
        self.extra = [rng.choice([1, 3]) for _ in range(2)]

    def right(self, changed, step, attrs):
        total = self.const[step] + sum(k * v for k, v in zip(self.coef[step], attrs))
        position, value = self.where[step]
        if attrs[position] == value:
            total += self.extra[step] + (2 if changed else 0)
        return total % 4

    def _level(self, x):
        return x[self.a] - x[self.b]

    def requires(self, target, other):
        return (self._level(target) - self._level(other) == 1
                and target[self.c] - other[self.c] == 0)

    def locks(self, finished, other):
        return (-1 <= self._level(finished) - self._level(other) <= 1
                and (sum(finished) - sum(other)) % 4 == 1)
