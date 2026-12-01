"""Tests for the Stage XVIII-c contextual learner.

Uses worlds that have already been used by an earlier stage, plus synthetic memories.
"""
import unittest

from stage17.devlocks import locked
from stage18.run import Truth, false_in, scene_for
from stage18b.facts import facts_of
from stage18b.learner import Verified
from stage18b.run import train
from stage18c.learner import Contextual


def lifetime(learner, rules, name, seed, count, phase=0):
    for index in range(count):
        train(learner, rules, scene_for(rules, name, seed, phase, index), set())


class Stage18c(unittest.TestCase):
    def test_one_world_acts_as_before(self):
        """Inside one settled world, nothing changes."""
        rules = locked("alpha", 72001)
        old, new = Verified("baby"), Contextual("baby")
        lifetime(old, rules, "alpha", 72001, 60)
        lifetime(new, rules, "alpha", 72001, 60)
        self.assertEqual(old.worlds[0]["contexts"][0].own,
                         new.worlds[0]["contexts"][0].own)
        self.assertEqual(len(new.worlds), 1)

    def test_established_is_true_for_its_world(self):
        rules = locked("alpha", 72001)
        learner = Contextual("baby")
        lifetime(learner, rules, "alpha", 72001, 60)
        self.assertGreater(learner.promoted, 0)
        self.assertEqual(false_in(Truth(rules), learner.core[0]), 0)

    def test_a_rival_law_blocks_establishment(self):
        """While the working view holds a law that contradicts the established one, nothing new
        is established, and the pending evidence is kept."""
        rules = locked("alpha", 72001)
        learner = Contextual("baby")
        lifetime(learner, rules, "alpha", 72001, 40)
        core = learner.core[0]
        view = learner.worlds[0]
        before = len(facts_of(core))
        # a rival law: the same keys, a different choice
        rival = view["contexts"][0].__class__()
        for key, mask in list(view["contexts"][0].own.items())[:8]:
            rival.own[key] = (mask & ~1) | 1
        view["contexts"].append(rival)
        pending_before = len(learner.pend[0])
        learner._establish(0)
        self.assertEqual(len(facts_of(learner.core[0])), before)
        self.assertGreaterEqual(len(learner.pend[0]), pending_before - 8)

    def test_failed_lifetime_is_clean(self):
        """The lifetime that failed Stage XVIII-b's P6: no false established fact, and D's
        success is unchanged."""
        from stage18b import study
        worlds, labels, _, _ = study.four("sealed", ["q7", "q8", "q9", "q10"], 99006)
        learner = Contextual("baby")
        seen = [set() for _ in worlds]
        success = []
        for visit, w in ((0, 0), (1, 1), (2, 2), (3, 0), (4, 3)):
            for index in range(120):
                row = train(learner, worlds[w],
                            scene_for(worlds[w], labels[w], 99006, visit, index), seen[w])
                success.append(int(row["success"]))
        truth = [Truth(w) for w in worlds]
        for i, memory in enumerate(learner.core):
            for t in truth:
                self.assertEqual(false_in(t, memory), 0,
                                 f"memory {i} has a fact false for a visited world")
        # the fact that failed Stage XVIII-b is not established anywhere
        for memory in learner.core:
            self.assertNotIn(("c", 1, 0, 0, 3, 0, 2), facts_of(memory))
        # D's success is unchanged: 101 of 120
        self.assertEqual(sum(success[480:]), 101)


if __name__ == "__main__":
    unittest.main()
