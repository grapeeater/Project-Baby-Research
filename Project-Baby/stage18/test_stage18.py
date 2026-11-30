import unittest
from random import Random

from stage17 import tasks
from stage17.devlocks import locked
from stage17.learner import Planning
from stage17.world import run_episode
from stage18 import measure
from stage18.learner import Persisting, fork
from stage18.run import Truth, false_in, frozen, scene_for, train


def lifetime(learner, rules, name, seed, count, phase=0):
    rows = []
    for index in range(count):
        rows.append(train(learner, rules, scene_for(rules, name, seed, phase, index), set()))
    return rows


class Stage18(unittest.TestCase):
    def test_one_world_acts_as_before(self):
        """With a single world she does exactly what the Stage XVII learner does."""
        rules = locked("alpha", 72001)
        old, new = Planning("baby"), Persisting("baby")
        a = lifetime(old, rules, "alpha", 5, 60)
        b = lifetime(new, rules, "alpha", 5, 60)
        self.assertEqual([r["log"] for r in a], [r["log"] for r in b])
        self.assertEqual(len(new.worlds), 1)
        self.assertEqual(old.relations.yes, new.relations.yes)
        self.assertEqual(old.locking.yes, new.locking.yes)

    def test_second_world_gets_its_own_memory_and_nothing_false_is_kept(self):
        first, second = locked("alpha", 72001), locked("k1", 72001)
        truths = [Truth(first), Truth(second)]
        learner = Persisting("baby")
        lifetime(learner, first, "alpha", 5, 60)
        lifetime(learner, second, "k1", 5, 60, phase=1)
        self.assertEqual(len(learner.worlds), 2)
        for memory in learner.worlds:
            self.assertEqual(min(false_in(t, memory) for t in truths), 0)

    def test_fork_is_independent_and_keeps_explanations(self):
        rules = locked("alpha", 72001)
        learner = Persisting("baby")
        lifetime(learner, rules, "alpha", 5, 40)
        memory = learner.worlds[0]
        memory["relations"].hypotheses()
        copy = fork(memory)
        self.assertIs(copy["relations"].parts, memory["relations"].parts)
        copy["relations"].yes.add(-1)
        copy["contexts"][0].own[("x",)] = 1
        self.assertNotIn(-1, memory["relations"].yes)
        self.assertNotIn(("x",), memory["contexts"][0].own)

    def test_a_frozen_copy_changes_nothing_it_stores(self):
        first, second = locked("alpha", 72001), locked("k1", 72001)
        learner = Persisting("baby")
        lifetime(learner, first, "alpha", 5, 40)
        lifetime(learner, second, "k1", 5, 40, phase=1)

        def stored():
            return [(len(m["relations"].yes), len(m["relations"].no), len(m["locking"].yes),
                     [dict(c.own) for c in m["contexts"]]) for m in learner.worlds]

        before = stored(), learner.home, len(learner.worlds)
        for index in range(10):
            scene = tasks.short(first, Random(f"frozen/{index}"), set(), index)
            run_episode(frozen(learner), first, scene, False, 0)
        self.assertEqual(before, (stored(), learner.home, len(learner.worlds)))


    def test_persistent_context_carries_only_which_world(self):
        first, second = locked("alpha", 72001), locked("k1", 72001)
        learner = Persisting("baby")
        lifetime(learner, first, "alpha", 5, 40)
        lifetime(learner, second, "k1", 5, 40, phase=1)

        def stored():
            return [(sorted(m["relations"].yes), sorted(m["relations"].no),
                     sorted(m["locking"].yes), sorted(m["locking"].no),
                     [dict(c.own) for c in m["contexts"]], dict(m["tests"]),
                     {k: list(v) for k, v in m["record"].items()}) for m in learner.worlds]

        def state():
            return stored(), learner.home, len(learner.worlds), learner.identified

        before, known = state(), None
        for index in range(10):
            scene = tasks.short(first, Random(f"carry/{index}"), set(), index)
            mine = frozen(learner)
            mine.identified = known
            run_episode(mine, first, scene, False, 0)
            known = mine.keep_context()
        self.assertEqual(known, 0)                   # the questions are all from the first world
        self.assertEqual(before, state())


    def test_transfer_rows(self):
        """The registered transfer rule, on drawn curves: tasks to 90% are set by hand."""
        def rows(arm, tasks):
            curve = [0.0 if tasks is None or k < tasks else 1.0 for k in range(31)]
            out = []
            for seed in range(48):
                row = dict(sets=["a", "b", "c", "a+x"], seed=seed, arm=arm)
                if arm == "truth":
                    row["curve"] = curve
                else:
                    row["visits"] = [None] * 4 + [dict(curve=curve)]
                out.append(row)
            return out

        def judged(mine, new, truth):
            moved = measure.transfer(rows("new", mine), rows("wiped", new), rows("truth", truth))
            return measure.transfer_revised(moved), measure.transfer_original(moved)

        self.assertEqual(judged(8, 14, 8), (True, False))      # the ceiling, short of half
        self.assertEqual(judged(10, 20, 10), (True, True))
        self.assertEqual(judged(11, 15, 10), (True, False))    # saves 4 of 5: exactly 80%
        self.assertEqual(judged(12, 15, 10), (False, False))   # saves 3 of 5
        self.assertEqual(judged(6, 14, 8), (True, True))       # more than the ceiling saves
        self.assertEqual(judged(14, 14, 8), (False, False))    # saves nothing
        self.assertEqual(judged(8, 14, 14), (False, False))    # nothing to save: not measurable
        self.assertEqual(judged(8, 14, None), (False, False))  # the ceiling never gets there
        self.assertEqual(judged(8, None, 8)[0], False)         # nor the new learner
        self.assertEqual(judged(None, 14, 8), (False, False))  # nor she


if __name__ == "__main__":
    unittest.main()
