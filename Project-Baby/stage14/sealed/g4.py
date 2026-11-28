"""Sealed Stage XIV world family G4. Do not show to the learner's builder."""
from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"stage14-g4-{seed}")
        # two features form a two-level rank (major, then minor); the last one alternates
        self.major, self.minor, self.other_feature = rng.sample(range(3), 3)
        self.descending = rng.choice((False, True))
        self.reach = rng.choice((2, 3))
        # choice: each step reads its own feature, counting up or down from an offset
        self.read = rng.sample((self.minor, self.other_feature), 2)
        self.sign = rng.choice((1, -1))
        self.offset = rng.randrange(4)
        # change: shifts the choice on one half of the major feature's range
        self.gate_high = rng.choice((False, True))
        self.shift = rng.choice((1, 2, 3))

    def rank(self, attrs):
        value = 4 * attrs[self.major] + attrs[self.minor]
        return 15 - value if self.descending else value

    def right(self, changed, step, attrs):
        choice = self.sign * attrs[self.read[step]] + self.offset
        if changed and (attrs[self.major] >= 2) == self.gate_high:
            choice += self.shift
        return choice % 4

    def requires(self, target, other):
        gap = self.rank(target) - self.rank(other)
        odd_one = self.other_feature
        return 0 < gap <= self.reach and (target[odd_one] - other[odd_one]) % 2 == 1
