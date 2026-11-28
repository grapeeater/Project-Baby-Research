from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"stage13-f4-{seed}")
        self.signs = tuple(rng.choice((1, -1)) for _ in range(3))
        self.first, self.second, self.third = rng.sample(range(3), 3)
        self.offset = rng.randrange(4)
        self.stride = rng.choice((1, 3))
        self.special = rng.randrange(4)
        self.shift = rng.choice((1, 2, 3))

    def right(self, changed, step, attrs):
        choice = (attrs[self.first] - attrs[self.second]
                  + self.offset + self.stride * step) % 4
        if changed and attrs[self.third] == self.special:
            choice = (choice + self.shift) % 4
        return choice

    def requires(self, target, other):
        gaps = [(t - o) * s for t, o, s in zip(target, other, self.signs)]
        return min(gaps) >= 0 and 1 <= sum(gaps) <= 2
