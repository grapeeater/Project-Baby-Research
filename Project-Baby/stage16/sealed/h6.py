"""Hidden-rule world h6.

Prerequisite: only targets with the same total are related. The positions get seeded
weights 0, 1, 2; `other` comes first when its weighted sum is strictly larger than the
target's (it carries the same amount, shifted toward the heavier positions).

Choice: step 0 is the total of the values plus an offset; step 1 is the gap between the
largest and smallest value, plus one position's value, plus an offset (mod 4). Changed
law: targets whose three values are all different move one place back.
"""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"h6/{seed}")
        self.weights = tuple(rng.sample(range(3), 3))
        self.offsets = (rng.randrange(4), rng.randrange(4))
        self.anchor = rng.randrange(3)

    def _tilt(self, attrs):
        return sum(w * v for w, v in zip(self.weights, attrs))

    def right(self, changed, step, attrs):
        if step == 0:
            choice = sum(attrs) + self.offsets[0]
        else:
            choice = max(attrs) - min(attrs) + attrs[self.anchor] + self.offsets[1]
        if changed and len(set(attrs)) == 3:
            choice -= 1
        return choice % 4

    def requires(self, target, other):
        return sum(other) == sum(target) and self._tilt(other) > self._tilt(target)
