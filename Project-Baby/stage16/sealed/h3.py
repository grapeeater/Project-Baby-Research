"""Sealed world h3.

Prerequisites (domino overlap): read each target's three values in a seed-chosen
position order. `other` must come first when its last two values are the target's
first two, and it reads as the smaller word under a seed-chosen ranking of values.

Choices: step 0 adds the first and last values, step 1 subtracts the first from the
middle (each plus a seed offset, mod 4).

Change: when the middle value is strictly the largest, the choice is mirrored (3 - c).
"""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"h3/{seed}")
        self.order = tuple(rng.sample(range(3), 3))
        self.rank = tuple(rng.sample(range(4), 4))
        self.offsets = (rng.randrange(4), rng.randrange(4))

    def _word(self, attrs):
        return tuple(self.rank[attrs[p]] for p in self.order)

    def right(self, changed, step, attrs):
        first, middle, last = attrs
        if step == 0:
            choice = (first + last + self.offsets[0]) % 4
        else:
            choice = (middle - first + self.offsets[1]) % 4
        if changed and middle > first and middle > last:
            choice = 3 - choice
        return choice

    def requires(self, target, other):
        t, o = self._word(target), self._word(other)
        return o[1:] == t[:2] and o < t
