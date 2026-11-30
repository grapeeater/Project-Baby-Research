import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q4/{seed}")
        # Prerequisites and locks are both ordered by one signed score.
        self.signs = [1, 1, 1]
        self.signs[rng.randrange(3)] = -1
        self.reach = 3
        self.need_pos = rng.randrange(3)
        self.need_set = (1, 3)
        # Choice rule: one (weights, constant, extra) per dial step.
        self.steps = []
        for _ in range(2):
            weights = [rng.randrange(4) for _ in range(3)]
            weights[rng.randrange(3)] = rng.choice((1, 3))
            self.steps.append((weights, rng.randrange(4), rng.choice((1, 2, 3))))
        self.pos = rng.randrange(3)
        self.value = rng.randrange(4)

    def _score(self, attrs):
        return sum(s * a for s, a in zip(self.signs, attrs))

    def right(self, changed, step, attrs):
        weights, constant, extra = self.steps[step]
        total = constant + sum(w * a for w, a in zip(weights, attrs))
        # The second law moves the special case to a neighbouring value.
        value = (self.value + 1) % 4 if changed else self.value
        if attrs[self.pos] == value:
            total += extra
        return total % 4

    def requires(self, target, other):
        gap = self._score(target) - self._score(other)
        p = self.need_pos
        return 1 <= gap <= self.reach and (target[p] + other[p]) % 4 in self.need_set

    def locks(self, finished, other):
        gap = self._score(finished) - self._score(other)
        p = self.need_pos
        return -3 <= gap <= 1 and finished[p] - other[p] == 2
