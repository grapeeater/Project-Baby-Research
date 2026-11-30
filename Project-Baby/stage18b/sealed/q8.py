import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q8/{seed}")
        # prerequisite and lock parameters
        self.lead, self.side = rng.sample(range(3), 2)
        # choice law, one set per dial step
        self.laws = []
        for _ in range(2):
            weights = [rng.choice((1, 2, 3)) for _ in range(3)]
            constant = rng.randrange(4)
            position = rng.randrange(3)
            value = rng.randrange(4)
            amount = rng.choice((1, 2, 3))
            other_amount = rng.choice([a for a in (1, 2, 3) if a != amount])
            self.laws.append((weights, constant, position, value, amount, other_amount))

    def right(self, changed, step, attrs):
        weights, constant, position, value, amount, other_amount = self.laws[step]
        total = constant + sum(w * a for w, a in zip(weights, attrs))
        if attrs[position] == value:
            total += other_amount if changed else amount
        return total % 4

    def _rise(self, first, second):
        rest = 3 - self.lead - self.side
        return first[self.lead] + first[rest] - second[self.lead] - second[rest]

    def requires(self, target, other):
        mix = target[self.side] - other[self.side] + other[self.lead]
        return 1 <= self._rise(target, other) <= 2 and 1 <= mix <= 3

    def locks(self, finished, other):
        mix = finished[self.side] - other[self.side] + other[self.lead]
        return 0 <= self._rise(finished, other) <= 3 and mix in (-2, -1, 0, 4, 5)
