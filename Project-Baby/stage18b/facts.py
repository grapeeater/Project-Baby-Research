"""Stored facts written as plain tuples, and their truth in a world. No learner is needed to check
them, so a saved record can be replayed in full.

("ry", p)  p is a prerequisite pair          ("rn", p)  p is not          ("rs", p, q, ...) one is
("ly", p)  p locks                           ("ln", p)  p does not        ("ls", p, q, ...) one does
("c", law, step, a0, a1, a2, mask)           a verified choice rule; the mask holds what it may be
"""
from stage18.run import Truth

__all__ = ["Truth", "facts_of", "is_false", "Stream", "unpack"]


def facts_of(memory):
    out = set()
    for kind, name in (("r", "relations"), ("l", "locking")):
        relation = memory[name]
        out.update((kind + "y", int(p)) for p in relation.yes)
        out.update((kind + "n", int(p)) for p in relation.no)
        out.update((kind + "s", *sorted(map(int, group))) for group in relation.some)
    for law, context in enumerate(memory["contexts"]):
        out.update(("c", law, int(step), *map(int, attrs), int(mask))
                   for (step, attrs), mask in context.own.items())
    return out


def is_false(truth, fact):
    kind = fact[0]
    if kind == "c":
        return not fact[6] >> truth.right[fact[2], tuple(fact[3:6])] & 1
    real = truth.relations if kind[0] == "r" else truth.locking
    if kind[1] == "y":
        return fact[1] not in real
    if kind[1] == "n":
        return fact[1] in real
    return not any(p in real for p in fact[1:])


class Stream:
    """Sets of facts under names (memory ids), recorded as what changed after each task."""
    def __init__(self):
        self.now = {}

    def step(self, held):
        """held: {name: set of facts}. Returns [[name, added, removed], ...] and, for a memory
        that is gone, [name, None, None]."""
        out = []
        for name, facts in held.items():
            before = self.now.get(name)
            if before is None:
                out.append([name, sorted(map(list, facts), key=str), []])
            elif before != facts:
                out.append([name, sorted(map(list, facts - before), key=str),
                            sorted(map(list, before - facts), key=str)])
        out.extend([name, None, None] for name in self.now if name not in held)
        self.now = dict(held)
        return out


def unpack(changes):
    """Rebuild {name: facts} after each task from the recorded changes."""
    now = {}
    for change in changes:
        for name, added, removed in change:
            if added is None:
                del now[name]
                continue
            facts = now.setdefault(name, set())
            facts -= {tuple(f) for f in removed}
            facts |= {tuple(f) for f in added}
        yield now
