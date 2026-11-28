from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"stage13-f2-{seed}")
        self.order = rng.sample(range(3), 3)
        self.lower = rng.random() < 0.5
        self.i, self.j, self.k = rng.sample(range(3), 3)
        self.off0 = rng.randrange(4)
        self.off1 = rng.randrange(4)
        self.flip_low = rng.random() < 0.5

    def right(self, changed, step, attrs):
        a, b = attrs[self.i], attrs[self.j]
        if step == 0:
            v = a + b + self.off0
        else:
            v = a - b + self.off1
            low = attrs[self.k] < 2
            if changed and low == self.flip_low:
                v += 2
        return v % 4

    def requires(self, target, other):
        edge = 0 if self.lower else 3
        for p in self.order:
            if target[p] != edge:
                expected = list(target)
                expected[p] += -1 if self.lower else 1
                return tuple(other) == tuple(expected)
        return False
