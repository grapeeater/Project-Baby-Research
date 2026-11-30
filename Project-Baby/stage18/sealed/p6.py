from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"p6/{seed}")
        self.tables = []
        for _ in range(2):
            old = [rng.randrange(4) for _ in range(16)]
            new = list(old)
            for k in rng.sample(range(16), 5):
                new[k] = (new[k] + rng.choice((1, 2, 3))) % 4
            self.tables.append((old, new))
        self.slopes = [rng.choice((1, 3)) for _ in range(2)]

    def right(self, changed, step, attrs):
        a, b, c = attrs
        table = self.tables[step][1 if changed else 0]
        if step == 0:
            return (table[4 * a + b] + self.slopes[0] * c) % 4
        return (table[4 * b + c] + self.slopes[1] * a) % 4

    def requires(self, target, other):
        a, b, c = target
        d, e, f = other
        return 1 <= (b + c) - (e + f) <= 3 and (a - d) % 4 in (1, 2)

    def locks(self, finished, other):
        a, b, c = finished
        d, e, f = other
        return b - e == 1 and 0 <= a - d <= 1
