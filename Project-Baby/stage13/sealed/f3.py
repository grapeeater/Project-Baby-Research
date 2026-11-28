from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"stage13-f3-{seed}")
        self.give, self.take = rng.sample(range(3), 2)
        self.direction = rng.choice((1, -1))
        self.read = rng.sample(range(3), 2)
        self.offset = (rng.randrange(4), rng.randrange(4))
        self.marker = rng.randrange(3)
        self.special = rng.randrange(4)

    def right(self, changed, step, attrs):
        choice = (attrs[self.read[step]] + self.offset[step]) % 4
        if changed and step == 1 and attrs[self.marker] == self.special:
            choice = (choice + 2) % 4
        return choice

    def requires(self, target, other):
        return (other[self.give] == target[self.take]
                and (sum(target) - sum(other)) * self.direction > 0)
