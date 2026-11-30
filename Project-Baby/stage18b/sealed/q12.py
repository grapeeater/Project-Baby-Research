import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"q12/{seed}")
        self.link = rng.randrange(3)
        self.rival = rng.choice([p for p in range(3) if p != self.link])
        self.rules = []
        for _ in range(2):
            mults = tuple(rng.choice((1, 2, 3)) for _ in range(3))
            const = rng.randrange(4)
            spot = rng.randrange(3)
            value = rng.randrange(4)
            bonus = rng.choice((1, 2, 3))
            other_bonus = rng.choice([b for b in (0, 1, 2, 3) if b != bonus])
            self.rules.append((mults, const, spot, value, bonus, other_bonus))

    def right(self, changed, step, attrs):
        mults, const, spot, value, bonus, other_bonus = self.rules[step]
        total = const + sum(m * a for m, a in zip(mults, attrs))
        if attrs[spot] == value:
            total += other_bonus if changed else bonus
        return total % 4

    def requires(self, target, other):
        rise = sum(target) - sum(other)
        mix = target[self.link] + other[self.rival]
        return 1 <= rise <= 3 and mix % 4 in (1, 2)

    def locks(self, finished, other):
        level = sum(finished) - sum(other)
        mix = finished[self.link] + other[self.rival]
        return 0 <= level <= 1 and mix % 4 == 0
