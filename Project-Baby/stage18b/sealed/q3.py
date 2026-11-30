"""A sealed world with prerequisites and locks."""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q3/{seed}")
        # which of the three values counts against the rank
        self.minus = rng.randrange(3)
        first, second = [i for i in range(3) if i != self.minus]
        if rng.random() < 0.5:
            first, second = second, first
        self.first, self.second = first, second

        # choice law, one entry per dial step
        self.coef = []
        self.const = []
        self.where = []
        self.extra = []
        for _ in range(2):
            self.coef.append(tuple(rng.choice((1, 2, 3)) for _ in range(3)))
            self.const.append(rng.randrange(4))
            self.where.append((rng.randrange(3), rng.randrange(4)))
            self.extra.append(rng.choice((1, 2, 3)))
        # the second law moves the special value and shifts the extra amount
        self.shift = [rng.choice((1, 2, 3)) for _ in range(2)]

    def right(self, changed, step, attrs):
        a, b, c = self.coef[step]
        total = a * attrs[0] + b * attrs[1] + c * attrs[2] + self.const[step]
        position, value = self.where[step]
        extra = self.extra[step]
        if changed:
            value = (value + self.shift[step]) % 4
        if attrs[position] == value:
            total += extra
        return total % 4

    def _rank(self, t):
        return t[0] + t[1] + t[2] - 2 * t[self.minus]

    def requires(self, target, other):
        gap = self._rank(target) - self._rank(other)
        cross = target[self.first] - other[self.second]
        return 1 <= gap <= 2 and cross in (-2, -1, 0, 1, 3)

    def locks(self, finished, other):
        if finished == other:
            return False
        gap = self._rank(finished) - self._rank(other)
        cross = finished[self.first] - other[self.second]
        return 0 <= gap <= 2 and cross % 4 == 2
