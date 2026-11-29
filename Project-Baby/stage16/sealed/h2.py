"""Sealed world h2.

Prerequisite: two hidden positions, "lead" and "link". The other target must be finished first when
its lead value equals this target's link value (a domino hand-off) and it comes earlier than this
target in dictionary order, reading lead, then link, then the remaining position.

Choice: each dial step adds the value in one position to the count of high values (2 or 3), plus a
step offset (mod 4).
Change: on the second dial step, targets whose hidden position holds a high value use the mirrored
choice (3 - c).
"""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"h2/{seed}")
        self.order = rng.sample(range(3), 3)  # lead, link, rest
        self.read = rng.sample(range(3), 2)
        self.offsets = [rng.randrange(4), rng.randrange(4)]
        self.mirror = rng.randrange(3)

    def right(self, changed, step, attrs):
        high = sum(v >= 2 for v in attrs)
        choice = (attrs[self.read[step]] + high + self.offsets[step]) % 4
        if changed and step == 1 and attrs[self.mirror] >= 2:
            choice = 3 - choice
        return choice

    def requires(self, target, other):
        lead, link, _ = self.order
        if other[lead] != target[link]:
            return False
        return tuple(other[p] for p in self.order) < tuple(target[p] for p in self.order)
