"""Hidden world family 7. Standard library only, deterministic per seed."""
from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"f7:{seed}")
        self.k = rng.randrange(3)        # attribute the choice reads
        self.m = rng.choice((1, 2, 3))   # how far each step moves the choice
        self.a = rng.randrange(3)        # position of the prerequisite's value
        self.b = rng.randrange(3)        # position of the dependent's value
        self.j = (self.k + 1) % 3        # attribute that marks the changed choices

    def right(self, changed, step, attrs):
        choice = (attrs[self.k] + self.m * step) % 4
        if changed and step == 0 and attrs[self.j] >= 2:
            choice = (choice + 2) % 4
        return choice

    def requires(self, target, other):
        return sum(other) < sum(target) and other[self.a] == target[self.b]
