"""Development worlds with rule shapes the Stage XVII learner cannot express: a used world's choices
with a replaced prerequisite rule. Every rule strictly lowers the sum of values, so no cycles.

three    three conditions at once
either   one of two unrelated conditions
switched which condition applies depends on one of the target's values
"""
from random import Random

from stage17.explore import family

FORMS = ("three", "either", "switched")


class Odd:
    def __init__(self, name, seed, form):
        base = family(name, seed)
        self.right, self.form = base.right, form
        rng = Random(f"odd/{name}/{seed}/{form}")
        self.a, self.b, self.c = rng.sample(range(3), 3)
        self.r = rng.randrange(2)

    def requires(self, t, o):
        drop = sum(t) - sum(o)
        a, b, c = self.a, self.b, self.c
        if self.form == "three":
            return drop in (1, 2) and -1 <= t[a] - o[a] <= 1 and (t[b] + o[c]) % 2 == self.r
        if self.form == "either":
            return (drop == 1 and t[a] == o[a]) or (drop == 2 and t[b] == o[b])
        if t[a] >= 2:
            return drop == 1 and abs(t[b] - o[b]) <= 1
        return drop in (1, 2) and (t[c] + o[c]) % 4 in (self.r, self.r + 2)
