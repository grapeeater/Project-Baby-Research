"""How much evidence does the learner have about a rival choice law, and how good is it?

Two situations, both on worlds that have already been used:

* the Stage XVIII-b lifetime that failed: world D has A's prerequisites and locks but another
  world's choices, so D looks like A with a changed rule;
* a Stage XVI-style world whose own rule changes half-way through a life.

For each task the trace prints how the working view's choice contexts relate: how many choices
they share, how many agree, and how that compares with what the same two laws agree on over
*every* attribute key (the truth, which the learner does not have).

py -3.12 -m stage18c.trace_identity [seed]
"""
import sys

from stage12.learner import TUPLES
from stage18.run import scene_for, train
from stage18b import study
from stage18b.learner import Verified

KEY = ["q7", "q8", "q9", "q10"]


def shared(one, other):
    """(same, total) over keys where both have one settled choice."""
    same = total = 0
    for key, mask in one.own.items():
        theirs = other.own.get(key)
        if not theirs:
            continue
        if mask & (mask - 1) or theirs & (theirs - 1):
            continue
        total += 1
        same += mask == theirs
    return same, total


def whole_law(rules, other):
    """Agreement of another world's law with this one over every attribute key."""
    same = total = 0
    for step in (0, 1):
        for attrs in TUPLES:
            total += 1
            same += rules.right(False, step, attrs) == other.right(False, step, attrs)
    return same, total


class Traced(Verified):
    def _show(self, label):
        core = self.core[self.home]
        view = self.worlds[self.home]
        parts = []
        for i, ctx in enumerate(view["contexts"]):
            row = [f"{len(ctx.own)}"]
            for j, other in enumerate(view["contexts"]):
                if j <= i:
                    continue
                same, total = shared(ctx, other)
                row.append(f"vs{j}: {same}/{total}")
            parts.append(" ".join(row))
        print(f"  {label}: core {[len(c.own) for c in core['contexts']]}"
              f" view [{'; '.join(parts)}] pend {[len(p) for p in self.pend]}")


def main(seed=99006):
    worlds, labels, _, _ = study.four("sealed", KEY, seed)
    learner = Traced("baby")
    seen = [set() for _ in worlds]
    for visit, w in ((0, 0), (1, 1), (2, 2), (3, 0), (4, 3)):
        print(f"visit {visit} in {labels[w]}")
        for index in range(120):
            train(learner, worlds[w], scene_for(worlds[w], labels[w], seed, visit, index),
                  seen[w])
            if index % 10 == 0 or learner.events[-1:] != [""] and index == 119:
                learner._show(f"task {index}")
    print("events", learner.events)
    print("memories", len(learner.worlds))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 99006)
