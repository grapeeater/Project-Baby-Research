from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"stage13-f1-{seed}")
        order = rng.sample(range(3), 3)
        self.k0, self.k1, self.keep = order
        self.off0 = rng.randrange(4)
        self.off1 = rng.randrange(4)
        self.gate = rng.choice([a for a in range(3)])
        self.gate_value = rng.randrange(4)
        self.shift = rng.choice((1, 2, 3))
        self.down = rng.random() < 0.5

    def right(self, changed, step, attrs):
        if step == 0:
            v = attrs[self.k0] + self.off0
        else:
            v = attrs[self.k1] + self.off1
        if changed and attrs[self.gate] == self.gate_value:
            v += self.shift
        return v % 4

    def requires(self, target, other):
        if other[self.keep] != target[self.keep]:
            return False
        step = -1 if self.down else 1
        return sum(other) == sum(target) + step
