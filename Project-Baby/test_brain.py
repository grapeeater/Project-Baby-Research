import pickle
import unittest

from brain import Model, Planner
from common import Board, Node, State


def supply_goal(model, goal, inverse=False):
    for mark in ("0", "1"):
        for output in (0, 1):
            model.set_output(goal, mark, f"out{output}", output == (int(mark) ^ inverse))


class BrainTests(unittest.TestCase):
    def setUp(self):
        self.board = Board((Node("near", 3, (1,)), Node("far", 1, (), True)), 3)
        self.start = State(0, 3)
        self.model = Model(exact=True)
        self.model.set_sensor("near", {"0": 1, "1": 1})
        self.model.set_sensor("far", {"-": 1})
        supply_goal(self.model, "a")
        supply_goal(self.model, "b", inverse=True)

    def test_last_reader_and_shared_binding(self):
        planner = Planner("baby", self.model)
        first, info = planner.decide(self.board, "a", self.start)
        self.assertEqual((first, info["estimated_probe_cost"]), ("read", 3.0))
        second, info = planner.decide(self.board, "b", self.start)
        self.assertEqual((second, info["expansions"], info["cross_caller_hits"]), ("read", 0, 1))
        at_end = State(1, 1, "1")
        self.assertEqual(planner.decide(self.board, "a", at_end)[0], "out1")
        self.assertEqual(planner.decide(self.board, "b", at_end)[0], "out0")

    def test_ordinary_cache_has_complete_branches_and_reuses_equivalent_callers(self):
        supply_goal(self.model, "c")
        baseline = Planner("cache", self.model)
        baseline.decide(self.board, "a", self.start)
        _, repeated = baseline.decide(self.board, "c", self.start)
        self.assertEqual(repeated["expansions"], 0)
        policy = next(reversed(baseline.cache.values())).policy
        leaves = [moved.children[0][1].action for _, moved in policy.children]
        self.assertEqual(leaves, ["out0", "out1"])

    def test_failed_alternative_invalidates_when_later_sensor_appears(self):
        for mode in ("baby", "cache"):
            self.model.set_sensor("far", {"-": 1})
            planner = Planner(mode, self.model)
            self.assertEqual(planner.decide(self.board, "a", self.start)[0], "read")
            self.model.set_sensor("far", {"0": 1, "1": 1})
            action, info = planner.decide(self.board, "a", self.start)
            self.assertEqual((action, info["estimated_probe_cost"]), ("go0", 1.0))
            self.assertGreater(info["invalidations"], 0)

    def test_unknown_masks_and_paired_feedback_from_blank(self):
        model = Model()
        for _ in range(12):
            model.observe(self.board, "new", self.start, "out0", None, True)
        planner = Planner("baby", model)
        self.assertEqual(planner.decide(self.board, "new", self.start)[0], "abstain")
        for mark in ("0", "1"):
            for _ in range(2):
                model.observe(self.board, "new", State(1, 1, mark), "out0", None, True)
        self.assertEqual(planner.decide(self.board, "new", self.start)[0], "go0")
        model.observe(self.board, "new", State(1, 1), "out0", None, False)
        self.assertEqual(planner.decide(self.board, "new", self.start)[0], "abstain")

    def test_feedback_changes_only_observed_reader(self):
        model = Model()
        for _ in range(2):
            model.observe(self.board, "a", State(1, 2), "read", "-")
            model.observe(self.board, "a", self.start, "read", "0")
        old = model.sensor_version("near")
        self.assertEqual(model.sensor("far"), "silent")
        change = model.observe(self.board, "a", State(1, 2), "read", "1")
        self.assertIn("contradicted", change[0])
        self.assertEqual(model.sensor("far"), "unknown")
        model.observe(self.board, "a", State(1, 2), "read", "0")
        self.assertEqual((model.sensor("far"), model.sensor_version("near")), ("live", old))
        self.assertGreater(len(model.witnesses), 0)
        with self.assertRaises(ValueError):
            model.set_sensor("near", {"-": 1})

    def test_deadline_budget_and_checkpoint(self):
        for mode in ("baby", "cache", "fresh"):
            planner = Planner(mode, self.model)
            self.assertFalse(planner.decide(self.board, "a", State(0, 2))[1]["feasible"])
            action, info = planner.decide(self.board, "a", self.start)
            loaded = pickle.loads(pickle.dumps(planner))
            self.assertEqual(loaded.decide(self.board, "a", self.start)[0], action)
            self.assertTrue(info["feasible"])
        _, exhausted = Planner("baby", self.model, max_expansions=1).decide(self.board, "a", self.start)
        self.assertEqual(exhausted["status"], "search limit; unknown")

    def test_no_choice_common_to_whole_belief(self):
        # Pairwise overlap among action sets cannot justify a common choice at
        # larger supports. The initial two-bit tier has exactly two states.
        for mode in ("baby", "cache", "fresh"):
            planner = Planner(mode, self.model)
            self.assertEqual(planner.decide(self.board, "b", State(1, 1))[0], "abstain")
            self.assertEqual(planner.decide(self.board, "b", State(1, 1, "0"))[0], "out1")


if __name__ == "__main__":
    unittest.main()
