from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"s2-family-{seed}")
        self.key, self.low, self.high = rng.sample(range(3), 3)
        self.offset = rng.randrange(4)
        self.stride = rng.choice((1, 3))
        self.shift = rng.choice((1, 2, 3))
        self.mine, self.theirs = rng.sample(range(3), 2)
        self.sign = rng.choice((1, -1))

    def right(self, changed, step, attrs):
        choice = attrs[self.key] + self.offset + self.stride * step
        if changed and attrs[self.low] == attrs[self.high]:
            choice += self.shift
        return choice % 4

    def requires(self, target, other):
        return (self.sign * (sum(target) - sum(other)) > 0
                and target[self.mine] == other[self.theirs])
