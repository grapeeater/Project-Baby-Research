"""World q2."""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q2/{seed}")
        # two positions form a pair (first, second); the third stands apart
        self.first, self.second, self.third = rng.sample(range(3), 3)
        # choices
        self.weights = tuple(
            (rng.choice((1, 3)), rng.choice((0, 1, 2, 3)), rng.choice((1, 2, 3)))
            for _ in range(2))
        self.const = tuple(rng.randrange(4) for _ in range(2))
        self.where = rng.randrange(3)
        self.value = rng.randrange(4)
        self.bonus = rng.choice((1, 2, 3))
        self.shift = rng.choice((1, 2, 3))

    def _pair(self, attrs):
        return attrs[self.first] + attrs[self.second]

    def right(self, changed, step, attrs):
        w = self.weights[step]
        total = sum(k * v for k, v in zip(w, attrs)) + self.const[step]
        # the second law moves the extra amount to another position and resizes it
        where, bonus = self.where, self.bonus
        if changed:
            where, bonus = (where + 1) % 3, self.shift
        if attrs[where] == self.value:
            total += bonus
        return total % 4

    def requires(self, target, other):
        rise = self._pair(other) - self._pair(target)
        near = other[self.third] - target[self.third]
        return 1 <= rise <= 2 and near % 4 == 1

    def locks(self, finished, other):
        level = self._pair(finished) - self._pair(other)
        ahead = finished[self.third] - other[self.third]
        return -2 <= level <= 0 and ahead in (-2, 1)
