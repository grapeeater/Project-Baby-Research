"""Sealed world h1.

Prerequisite: two targets with the same total that agree in exactly one position. Of the two
positions where they differ, take the one ranked higher in a hidden priority order; the target
holding the larger value there must be finished first.

Choice: each dial step takes the difference of two positions plus a step offset (mod 4).
Change: when the remaining position holds the (possibly tied) largest value, the choice moves by 2.
"""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"h1/{seed}")
        self.priority = rng.sample(range(3), 3)
        self.pairs = []
        for _ in range(2):
            i, j, k = rng.sample(range(3), 3)
            self.pairs.append((i, j, k, rng.randrange(4)))

    def right(self, changed, step, attrs):
        i, j, k, offset = self.pairs[step]
        choice = (attrs[i] - attrs[j] + offset) % 4
        if changed and attrs[k] == max(attrs):
            choice = (choice + 2) % 4
        return choice

    def requires(self, target, other):
        differ = [p for p in self.priority if target[p] != other[p]]
        # Equal totals rule out a single differing position, so two means one agreement.
        if len(differ) != 2 or sum(target) != sum(other):
            return False
        return other[differ[0]] > target[differ[0]]
