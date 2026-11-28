"""Sealed world family s1. Do not show to the learner."""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"stage12-s1-{seed}")
        order = [0, 1, 2]
        rng.shuffle(order)
        self.p, self.q, self.r = order          # choice uses p and q; change compares r with q
        self.mult = rng.choice((1, 3))          # how much the step moves the choice
        self.offset = rng.randrange(4)
        self.shift = rng.choice((1, 2, 3))      # how far the change moves an altered choice
        order2 = [0, 1, 2]
        rng.shuffle(order2)
        self.i, self.j, self.k = order2         # prerequisite: shared k, sum of i and j one apart
        self.up = rng.choice((True, False))     # direction of the prerequisite ladder

    def right(self, changed, step, attrs):
        v = (attrs[self.p] + attrs[self.q] + self.mult * step + self.offset) % 4
        if changed and attrs[self.r] > attrs[self.q]:
            v = (v + self.shift) % 4
        return v

    def requires(self, target, other):
        if target[self.k] != other[self.k]:
            return False
        wt = target[self.i] + target[self.j]
        wo = other[self.i] + other[self.j]
        return wo == wt + 1 if self.up else wo == wt - 1
