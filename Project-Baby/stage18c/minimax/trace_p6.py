"""Trace how a second choice context entered established knowledge in the lifetime that failed
P6 in Stage XVIII-b. Development only; the worlds it reads are already used worlds.

py -3.12 -m stage18c.trace_p6 [seed]
"""
import sys

from stage18.run import Truth, scene_for, train
from stage18b import study
from stage18b.facts import facts_of, is_false
from stage18b.learner import Verified

KEY = ["q7", "q8", "q9", "q10"]


def sizes(memory):
    return [[len(c.own) for c in memory["contexts"]]]


def main(seed=99006):
    worlds, labels, _, _ = study.four("sealed", KEY, seed)
    learner = Verified("baby")
    seen = [set() for _ in worlds]
    truth = [Truth(w) for w in worlds]
    for visit, w in ((0, 0), (1, 1), (2, 2), (3, 0), (4, 3)):
        for index in range(120):
            before = [sizes(c) for c in learner.core]
            before_pending = [len(p) for p in learner.pend]
            train(learner, worlds[w], scene_for(worlds[w], labels[w], seed, visit, index),
                  seen[w])
            after = [sizes(c) for c in learner.core]
            if before != after:
                print(f"visit {visit} world {labels[w]} task {index}: core {before} -> {after};"
                      f" pending {before_pending} -> {[len(p) for p in learner.pend]};"
                      f" home {learner.home}")
                for i, m in enumerate(learner.core):
                    for j, c in enumerate(m["contexts"]):
                        bad = [f for f in facts_of(m) if f[0] == "c" and f[1] == j
                               and is_false(truth[0], f)]
                        if bad:
                            print(f"   memory {i} context {j}: {len(bad)} choice rules false"
                                  f" for A: {bad[:2]}")
        print(f"visit {visit} in {labels[w]}: memories {len(learner.worlds)}"
              f" core {[sizes(c) for c in learner.core]}"
              f" pending {[len(p) for p in learner.pend]} home {learner.home}"
              f" events {learner.events[-6:]}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 99006)
