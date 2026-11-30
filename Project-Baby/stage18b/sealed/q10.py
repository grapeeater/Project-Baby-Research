import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q10/{seed}")
        self.i = rng.randrange(3)
        self.j = rng.choice([k for k in range(3) if k != self.i])
        self.need = rng.randrange(4)
        self.lock = (self.need + rng.choice((1, 2, 3))) % 4
        self.rules = []
        for _ in range(2):
            coef = [rng.choice((1, 3)), rng.randrange(4), rng.randrange(4)]
            rng.shuffle(coef)
            self.rules.append((coef, rng.randrange(4), rng.randrange(3),
                               rng.randrange(4), rng.choice((1, 2, 3))))
        self.moved = rng.randrange(3)
        self.shift = rng.choice((1, 2, 3))

    def right(self, changed, step, attrs):
        coef, const, pos, value, extra = self.rules[step]
        total = const + sum(c * a for c, a in zip(coef, attrs))
        if attrs[pos] == value:
            total += extra
        # the second law reweights one value on the second dial step
        if changed and step == 1:
            total += self.shift * attrs[self.moved]
        return total % 4

    def level(self, attrs):
        # the third value counts downwards
        return attrs[self.i] + attrs[self.j] - attrs[3 - self.i - self.j]

    def requires(self, target, other):
        rise = self.level(target) - self.level(other)
        mix = target[self.j] + other[self.i] + other[self.j]
        return 1 <= rise <= 3 and mix % 4 == self.need

    def locks(self, finished, other):
        gap = self.level(finished) - self.level(other)
        cross = finished[3 - self.i - self.j] + other[self.i] + finished[self.j]
        return 0 <= gap <= 6 and cross in (self.lock + 1, self.lock + 4)
