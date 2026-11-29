"""Sealed world h7.

Prerequisites: one position is the lead, another the follow. Targets with an even
lead run their follow values upward, targets with an odd lead run them downward.
`other` is required if it has the same lead and sits one follow step earlier in
that direction, or if its lead is one lower and its follow value is the same.

Choices: (follow - third + a per-step shift) mod 4. Changed law: when the follow
value exceeds the third value, the choice moves two places.
"""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"h7/{seed}")
        self.lead, self.follow, self.third = rng.sample(range(3), 3)
        self.shift = rng.sample(range(4), 2)

    def right(self, changed, step, attrs):
        follow, third = attrs[self.follow], attrs[self.third]
        choice = follow - third + self.shift[step]
        if changed and follow > third:
            choice += 2
        return choice % 4

    def requires(self, target, other):
        lead, follow = target[self.lead], target[self.follow]
        if other[self.lead] == lead:
            direction = 1 if lead % 2 == 0 else -1
            return other[self.follow] == follow - direction
        return other[self.lead] == lead - 1 and other[self.follow] == follow
