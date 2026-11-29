import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"k3/{seed}")
        self.order = rng.sample(range(3), 3)
        self.remainder = rng.randrange(4)
        self.laws = []
        for _ in range(2):
            weights = [rng.randrange(4) for _ in range(3)]
            if not any(w % 2 for w in weights):
                weights[rng.randrange(3)] = rng.choice((1, 3))
            base = rng.randrange(4)
            place, value = rng.randrange(3), rng.randrange(4)
            first, second = rng.sample((1, 2, 3), 2)
            self.laws.append((weights, base, place, value, (first, second)))

    def right(self, changed, step, attrs):
        weights, base, place, value, extras = self.laws[step]
        total = base + sum(w * x for w, x in zip(weights, attrs))
        if attrs[place] == value:
            total += extras[1 if changed else 0]
        return total % 4

    def requires(self, target, other):
        a, b, c = self.order
        climb = sum(other) - sum(target) == 1
        match = (other[a] + target[b]) % 4 == self.remainder
        return climb and match
