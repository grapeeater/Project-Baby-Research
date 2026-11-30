from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"p4/{seed}")
        self.a, self.b, self.c = rng.sample(range(3), 3)
        self.shift = [rng.randrange(4) for _ in range(2)]

    def right(self, changed, step, attrs):
        x, y, z = attrs[self.a], attrs[self.b], attrs[self.c]
        if step == 0:
            looked = max(x, y) + self.shift[0]
            total = looked + z
        else:
            looked = min(y, z) + self.shift[1]
            total = looked + 3 * x + y
        pair = (x, y) if step == 0 else (y, z)
        if changed and pair[0] == pair[1]:
            total += 2
        return total % 4

    def _level(self, t):
        return t[self.a] - t[self.b]

    def requires(self, target, other):
        return (1 <= self._level(target) - self._level(other) <= 2
                and (target[self.c] + other[self.c]) % 4 in (1, 3))

    def locks(self, finished, other):
        return ((sum(finished) - sum(other)) % 4 == 1
                and finished[self.c] - other[self.c] == 0)
