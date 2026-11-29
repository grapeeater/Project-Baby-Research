from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"k8/{seed}")
        self.near, self.far = rng.sample(range(3), 2)
        self.remainder = rng.randrange(4)
        self.laws = []
        for _ in range(2):
            weights = [rng.randrange(4) for _ in range(3)]
            weights[rng.randrange(3)] = rng.choice((1, 3))
            constant = rng.randrange(4)
            position = rng.randrange(3)
            value = rng.randrange(4)
            extra, moved = rng.sample((1, 2, 3), 2)
            self.laws.append((weights, constant, position, value, extra, moved))

    def right(self, changed, step, attrs):
        weights, constant, position, value, extra, moved = self.laws[step]
        total = constant + sum(w * v for w, v in zip(weights, attrs))
        if attrs[position] == value:
            total += moved if changed else extra
        return total % 4

    def requires(self, target, other):
        higher = 1 <= sum(other) - sum(target) <= 2
        marked = (target[self.near] + other[self.far]) % 4 == self.remainder
        return higher and marked
