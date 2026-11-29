"""Sealed world h8.

Prerequisites: some positions (fixed by the seed) are read mirrored (v -> 3 - v).
After that reading, `other` is required if its largest value equals the target's
smallest value and at least one position shows that value in both.

Choices: the first step uses one position's visible value, the second step uses
the median visible value, each plus a per-step shift mod 4. Changed law: when all
three visible values differ, the choice is mirrored (c -> 3 - c).
"""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"h8/{seed}")
        self.mirrored = tuple(rng.random() < 0.5 for _ in range(3))
        self.pointer = rng.randrange(3)
        self.shift = (rng.randrange(4), rng.randrange(4))

    def right(self, changed, step, attrs):
        value = attrs[self.pointer] if step == 0 else sorted(attrs)[1]
        choice = (value + self.shift[step]) % 4
        if changed and len(set(attrs)) == 3:
            choice = 3 - choice
        return choice

    def _read(self, attrs):
        return tuple(3 - v if m else v for v, m in zip(attrs, self.mirrored))

    def requires(self, target, other):
        mine, theirs = self._read(target), self._read(other)
        link = min(mine)
        return target != other and max(theirs) == link and (link, link) in zip(mine, theirs)
