"""Hidden-rule world h5.

Prerequisite: read each target as a three-digit word, taking positions in a seeded
order. `other` comes first when it reads strictly smaller than `target` AND one of its
values (a seeded position) equals the target's value at a different seeded position.

Choice: step 0 reads one position plus an offset; step 1 is the difference of the other
two positions (mod 4). Changed law: when position p holds more than position q, the
choice moves two places on.
"""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"h5/{seed}")
        self.order = tuple(rng.sample(range(3), 3))
        self.give, self.take = rng.sample(range(3), 2)
        self.lead, self.plus, self.minus = rng.sample(range(3), 3)
        self.offset = rng.randrange(4)
        self.p, self.q = rng.sample(range(3), 2)

    def _word(self, attrs):
        return tuple(attrs[i] for i in self.order)

    def right(self, changed, step, attrs):
        if step == 0:
            choice = attrs[self.lead] + self.offset
        else:
            choice = attrs[self.plus] - attrs[self.minus]
        if changed and attrs[self.p] > attrs[self.q]:
            choice += 2
        return choice % 4

    def requires(self, target, other):
        return (self._word(other) < self._word(target)
                and other[self.give] == target[self.take])
