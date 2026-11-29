"""Sealed world h4.

Prerequisites (weight moves later): line the three positions up in a seed-chosen
order. `other` must come first when both have the same total and the target can be
made from `other` by moving points only from earlier positions to later ones.

Choices: step 0 is the largest value minus the smallest, step 1 is the value in the
middle position of the order plus the number of distinct values (each plus a seed
offset, mod 4).

Change: on step 1 only, targets with an odd total take the choice two places on.
"""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"h4/{seed}")
        self.order = tuple(rng.sample(range(3), 3))
        self.offsets = (rng.randrange(4), rng.randrange(4))

    def right(self, changed, step, attrs):
        if step == 0:
            return (max(attrs) - min(attrs) + self.offsets[0]) % 4
        choice = (attrs[self.order[1]] + len(set(attrs)) + self.offsets[1]) % 4
        if changed and sum(attrs) % 2 == 1:
            choice = (choice + 2) % 4
        return choice

    def requires(self, target, other):
        if target == other or sum(target) != sum(other):
            return False
        first, second = self.order[0], self.order[1]
        return (other[first] >= target[first]
                and other[first] + other[second] >= target[first] + target[second])
