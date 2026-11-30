from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"p7/{seed}")
        self.x, self.y, self.z = rng.sample(range(3), 3)
        self.mult = [[rng.choice((1, 2, 3)) for _ in range(3)] for _ in range(2)]
        self.const = [rng.randrange(4) for _ in range(2)]
        self.mark = rng.randrange(4)

    def right(self, changed, step, attrs):
        total = sum(m * v for m, v in zip(self.mult[step], attrs)) + self.const[step]
        if step == 0:
            partner = self.y if changed else self.z
            if attrs[self.x] == attrs[partner]:
                total += 2
        else:
            if attrs[self.y] == self.mark:
                total += 3 if changed else 1
        return total % 4

    def requires(self, target, other):
        gain = target[self.x] + target[self.y] - other[self.x] - other[self.y]
        step = target[self.z] + other[self.z]
        return gain == 1 and step in (1, 2, 3, 5, 6)

    def locks(self, finished, other):
        level = finished[self.x] + finished[self.y] - other[self.x] - other[self.y]
        behind = other[self.x] - finished[self.x]
        return level == 0 and behind in (1, -2, -3)
