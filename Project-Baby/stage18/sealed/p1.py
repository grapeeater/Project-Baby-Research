from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"p1/{seed}")
        self.a, self.b, self.c = rng.sample(range(3), 3)
        self.coef = [tuple(rng.randrange(4) for _ in range(3)) for _ in range(2)]
        self.const = [rng.randrange(4) for _ in range(2)]
        self.value = rng.randrange(4)
        self.extra = [rng.choice((1, 2, 3)) for _ in range(2)]

    def right(self, changed, step, attrs):
        total = sum(k * v for k, v in zip(self.coef[step], attrs)) + self.const[step]
        if changed:
            bonus = attrs[self.b] == attrs[self.c]
        else:
            bonus = attrs[self.a] == self.value
        if bonus:
            total += self.extra[step]
        return total % 4

    def requires(self, target, other):
        rise = self._rank(target) - self._rank(other)
        return 1 <= rise <= 2 and -1 <= target[self.c] - other[self.c] <= 1

    def locks(self, finished, other):
        rise = self._rank(finished) - self._rank(other)
        return 0 <= rise <= 1 and finished[self.b] - other[self.b] in (1, 2)

    def _rank(self, attrs):
        return attrs[self.a] + attrs[self.b] - attrs[self.c]
