"""Sealed world family s3. Do not share with the learner's author."""
import random


class Family:
    def __init__(self, seed):
        rng = random.Random(f"stage12-s3-{seed}")
        axes = [0, 1, 2]
        rng.shuffle(axes)
        self.row, self.col, self.colour = axes
        self.drow = rng.choice((1, -1))
        self.dcol = rng.choice((1, -1))
        order = [0, 1, 2]
        rng.shuffle(order)
        self.first, self.second = order[0], order[1]
        self.offset = rng.randrange(4)
        self.special = rng.randrange(4)

    def right(self, changed, step, attrs):
        if step == 0:
            value = attrs[self.first]
        else:
            value = (attrs[self.second] + self.offset) % 4
        if changed and attrs[self.colour] == self.special:
            value = 3 - value
        return value

    def requires(self, target, other):
        if target[self.colour] != other[self.colour]:
            return False
        dr = target[self.row] - other[self.row]
        dc = target[self.col] - other[self.col]
        return (dr == self.drow and dc == 0) or (dr == 0 and dc == self.dcol)
