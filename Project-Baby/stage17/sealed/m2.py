from random import Random


class Family:
    def __init__(self, seed):
        rng = Random(f"m2/{seed}")
        # per dial step: multiples, a constant, and a bonus when one position has a value
        self.weights = [[rng.randrange(4) for _ in range(3)] for _ in range(2)]
        self.const = [rng.randrange(4) for _ in range(2)]
        self.place = [rng.randrange(3) for _ in range(2)]
        self.mark = [rng.randrange(4) for _ in range(2)]
        self.bonus = [rng.randrange(1, 4) for _ in range(2)]
        # the changed law uses a different bonus amount
        self.new_bonus = [(x + rng.randrange(1, 4)) % 4 for x in self.bonus]

    def right(self, changed, step, attrs):
        value = self.const[step] + sum(w * x for w, x in zip(self.weights[step], attrs))
        if attrs[self.place[step]] == self.mark[step]:
            value += self.new_bonus[step] if changed else self.bonus[step]
        return value % 4

    def requires(self, target, other):
        return sum(other) - sum(target) in (1, 2) and (other[0] - target[0]) % 4 in (0, 1)

    def locks(self, finished, other):
        return sum(finished) == sum(other) and (finished[0] - other[0]) % 4 in (1, 2)
