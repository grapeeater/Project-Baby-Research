"""Hidden world family 8. Standard library only, deterministic per seed."""
from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"f8:{seed}")
        self.sign = rng.choice((1, 3))   # direction of the running total
        self.offset = rng.randrange(4)   # starting point of the choice
        self.k = rng.randrange(3)        # attribute whose zero marks the changed choices

    def right(self, changed, step, attrs):
        choice = (self.sign * sum(attrs) + step + self.offset) % 4
        if changed and attrs[self.k] == 0:
            choice = 3 - choice
        return choice

    def requires(self, target, other):
        return sum(target) - sum(other) == 1
