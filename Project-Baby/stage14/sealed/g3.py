"""Sealed Stage XIV world family G3. Do not show to the learner's builder."""
from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"stage14-g3-{seed}")
        # requirement: one feature of the target is matched against a different feature of the other
        self.mine, self.theirs = rng.sample(range(3), 2)
        # choice: difference of two features, plus an offset, advancing with the step
        self.first, self.second = rng.sample(range(3), 2)
        self.offset = rng.randrange(4)
        self.stride = rng.choice((1, 3))
        # change: shifts the choice on one half of one feature's range
        self.gate = rng.randrange(3)
        self.gate_high = rng.choice((False, True))
        self.shift = rng.choice((1, 2, 3))

    def right(self, changed, step, attrs):
        choice = attrs[self.first] - attrs[self.second] + self.offset + self.stride * step
        if changed and (attrs[self.gate] >= 2) == self.gate_high:
            choice += self.shift
        return choice % 4

    def requires(self, target, other):
        return other[self.theirs] == target[self.mine] and sum(other) < sum(target)
