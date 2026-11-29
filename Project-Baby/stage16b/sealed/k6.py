"""Hidden-rule world k6."""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"k6/{seed}")
        # prerequisite rule: totals differ by a little, and one position pair matches a remainder
        self.spot = rng.randrange(3)
        self.remainder = rng.randrange(4)
        # choice rule: per dial step, weighted sum plus a constant, plus a bonus on a condition
        self.steps = []
        for _ in range(2):
            weights = tuple(rng.choice((1, 2, 3)) for _ in range(3))
            first, second = rng.sample(range(3), 2)
            bonus = rng.choice((1, 2, 3))
            later = rng.choice([b for b in (1, 2, 3) if b != bonus])
            self.steps.append((weights, rng.randrange(4), first, second, bonus, later))

    def right(self, changed, step, attrs):
        weights, constant, first, second, bonus, later = self.steps[step]
        value = constant + sum(w * a for w, a in zip(weights, attrs))
        if attrs[first] == attrs[second]:
            value += later if changed else bonus
        return value % 4

    def requires(self, target, other):
        gap = sum(other) - sum(target)
        s = self.spot
        return 1 <= gap <= 2 and (other[s] + target[s]) % 4 == self.remainder
