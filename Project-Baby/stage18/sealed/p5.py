from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"p5/{seed}")
        self.weights = [(rng.choice((1, 3)), rng.randrange(4), rng.choice((1, 2, 3)))
                        for _ in range(2)]
        self.consts = [rng.randrange(4) for _ in range(2)]
        self.special = rng.randrange(4)

    def right(self, changed, step, attrs):
        a, b, c = attrs
        x, y, z = self.weights[step]
        total = x * a + y * b + z * c + self.consts[step]
        if step == 0:
            if c == self.special:
                total += 1 if changed else 2
        else:
            if (a == c) if changed else (a == b):
                total += 1
        return total % 4

    def requires(self, target, other):
        a, b, c = target
        d, e, f = other
        return 1 <= (a + b) - (d + e) <= 2 and 0 <= c - f <= 1

    def locks(self, finished, other):
        a, b, c = finished
        d, e, f = other
        return (a + b) - (d + e) == 0 and (c - f) % 4 in (1, 2)
