from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"p8/{seed}")
        self.x, self.y, self.z = rng.sample(range(3), 3)
        self.tables = [[[rng.randrange(4) for _ in range(4)] for _ in range(4)] for _ in range(2)]
        self.mult = [[rng.randrange(4) for _ in range(3)] for _ in range(2)]
        self.shift = rng.choice((1, 2, 3))
        self.row = rng.randrange(4)

    def right(self, changed, step, attrs):
        first, second = (self.x, self.y) if step == 0 else (self.y, self.z)
        a, b = attrs[first], attrs[second]
        total = self.tables[step][a][b] + sum(m * v for m, v in zip(self.mult[step], attrs))
        # second law: part of the lookup is shifted
        if changed and (a == self.row or (step == 1 and b == self.row)):
            total += self.shift
        return total % 4

    def requires(self, target, other):
        gain = target[self.x] - target[self.y] - other[self.x] + other[self.y]
        mix = target[self.z] + other[self.z]
        return gain == 1 and mix in (0, 1, 3, 4, 6)

    def locks(self, finished, other):
        level = finished[self.x] - finished[self.y] - other[self.x] + other[self.y]
        lead = finished[self.x] - other[self.x]
        return level == 0 and lead in (-2, 1, 3)
