import unittest

from stage11.env import Scene
from stage12.learner import Choices
from stage15 import measure as xv
from stage16.learner import Returning
from stage16.measure import checks, reaches, run


def returning_learner():
    """Two memories that disagree about one target's first step; the current one says 1."""
    learner = Returning("baby")
    scene = Scene(((0, 0, 0), (1, 1, 1)), (0,))
    old, now = Choices(), Choices()
    old.own[0, (0, 0, 0)] = 1 << 3
    now.own[0, (0, 0, 0)] = 1 << 1
    learner.contexts, learner.current = [old, now], 1
    learner._needs = lambda i, j: 0.0
    learner.start(scene)
    return learner


class ReturnTest(unittest.TestCase):
    def test_the_current_memory_leads_until_something_fails(self):
        self.assertEqual(returning_learner().choose((0, 0)), (0, 1))

    def test_after_a_failure_the_other_verified_choice_is_tried(self):
        learner = returning_learner()
        learner.observe((0, 0), (0, 1), False)
        self.assertEqual(learner.choose((0, 0)), (0, 3))
        learner.observe((0, 0), (0, 3), True)
        self.assertEqual(learner.current, 0)


class MeasureTest(unittest.TestCase):
    def test_a_stable_lifetime_is_unchanged_with_one_memory(self):
        rows = [run(("alpha", "change", 72001, arm), xv.family) for arm in ("previous", "new")]
        self.assertEqual(rows[0]["episodes"][:90], rows[1]["episodes"][:90])
        self.assertEqual(rows[1]["false_facts"] + rows[1]["false_rules"], 0)

    def test_reaching_ninety_percent_needs_a_full_window(self):
        self.assertEqual(reaches([True] * 12), 10)
        self.assertEqual(reaches([False] * 5 + [True] * 10), 14)
        self.assertIsNone(reaches([False] * 30))

    def test_a_missing_measure_does_not_pass(self):
        empty = dict(first_30=None, needed_to_90=None, late=None, on_return=None,
                     unaffected_probes=None, false_knowledge=0)
        self.assertFalse(any(v for k, v in checks(empty).items() if k != "A6_no_false_knowledge"))


if __name__ == "__main__":
    unittest.main()
