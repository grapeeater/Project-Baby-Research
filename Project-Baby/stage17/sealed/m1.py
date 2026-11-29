from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"m1/{seed}")
        # per dial step: a lookup on the first and third values, plus multiples
        self.table = [[[rng.randrange(4) for _ in range(4)] for _ in range(4)] for _ in range(2)]
        self.weights = [[rng.randrange(4) for _ in range(3)] for _ in range(2)]
        # the changed law shifts one row of each lookup
        self.row = [rng.randrange(4) for _ in range(2)]
        self.shift = [rng.randrange(1, 4) for _ in range(2)]

    def right(self, changed, step, attrs):
        a, b, c = attrs
        value = self.table[step][a][c]
        value += sum(w * x for w, x in zip(self.weights[step], attrs))
        if changed and a == self.row[step]:
            value += self.shift[step]
        return value % 4

    def requires(self, target, other):
        return 1 <= (target[1] + target[2]) - (other[1] + other[2]) <= 2 and (target[0] - other[0]) % 4 in (0, 1)

    def locks(self, finished, other):
        return finished[2] == other[2] and (finished[0] - other[0]) % 4 == 1
