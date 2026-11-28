"""Tests of the lifetime priors (on made-up evidence) and of the gate arithmetic."""
import pickle
import unittest

import numpy as np

from stage4.history_world import _board
from stage8.study import TYPES, run_board
from stage9.learner import ChangePrior, Lifetime, MAX_RUNS, MECHANISMS
from stage9.study import ARMS, assess, choose, summarize

TWO = (0.0, 1 / 112, 0.0)      # a fully identified two-state board
THREE = (0.0, 0.0, 1 / 41928)  # a fully identified three-state board


def feed(prior, evidence, boards):
    for _ in range(boards):
        prior.update(evidence)
    return prior


class PriorTest(unittest.TestCase):
    def test_starts_uniform(self):
        for remember in (False, True):
            np.testing.assert_allclose(ChangePrior(0.01, remember).probs(), [1 / 3] * 3)

    def test_stable_world_gives_deep_confidence(self):
        for remember in (False, True):
            prior = feed(ChangePrior(0.001, remember), TWO, 200)
            self.assertLess(prior.probs()[2], 0.008)
            self.assertLessEqual(len(prior.runs), MAX_RUNS)

    def test_a_change_is_noticed_within_a_few_boards(self):
        for remember in (False, True):
            prior = feed(ChangePrior(0.003, remember), TWO, 200)
            self.assertGreater(feed(prior, THREE, 3).probs()[2], 0.5)

    def test_memory_restores_an_old_world_and_change_alone_does_not(self):
        after = {}
        for remember in (False, True):
            prior = feed(ChangePrior(0.003, remember), TWO, 200)
            feed(prior, THREE, 200)
            after[remember] = feed(prior, TWO, 10).probs()[2]
        self.assertLess(after[True], 0.012)
        self.assertGreater(after[False], 0.05)

    def test_memory_is_not_contaminated_by_the_next_world(self):
        prior = feed(ChangePrior(0.003, True), TWO, 200)
        feed(prior, THREE, 5)
        two = max(prior.worlds, key=lambda counts: counts[1])
        self.assertAlmostEqual(two[2], 1.0, places=6)

    def test_pickle_round_trip_and_size(self):
        prior = feed(feed(ChangePrior(0.003, True), TWO, 100), THREE, 100)
        data = pickle.dumps(prior)
        copy = pickle.loads(data)
        np.testing.assert_array_equal(copy.probs(), prior.probs())
        self.assertLess(len(data), 40_000)
        copy.update(TWO)
        prior.update(TWO)
        np.testing.assert_array_equal(copy.probs(), prior.probs())


class BoardTest(unittest.TestCase):
    def test_first_board_does_not_fail_the_known_board(self):
        board, _ = _board(700007, "ternary", 2)
        for mechanism in MECHANISMS:
            for threshold in (0.995, 0.999):
                model = Lifetime(mechanism, 0.003, threshold).new_board()
                self.assertEqual(run_board(model, board)[1], 0)

    def test_real_board_updates_the_prior(self):
        life = Lifetime("memory", 0.003, 0.999)
        board, _ = _board(6, "binary", 0)
        model = life.new_board()
        run_board(model, board)
        life.finish(model)
        self.assertGreater(life.prior.probs()[1], 1 / 3)


def rows(cost, fail=lambda k: False):
    return [dict(k=k, seed=k, family="binary", board=[0, [], []], cost=cost(k),
                 failed=fail(k), wrong_words=int(fail(k)), survivors=1, prior=None)
            for k in range(600)]


def made_up(lifetimes, baby, fail=lambda kind, k: False):
    data = {}
    for kind in TYPES:
        for L in lifetimes:
            for arm in ARMS:
                if arm == "baby":
                    data[kind, L, arm] = rows(lambda k: baby(kind, k), lambda k: fail(kind, k))
                else:
                    data[kind, L, arm] = rows(lambda k: 60)
    return data


class GateTest(unittest.TestCase):
    def test_recovery_is_one_sided_and_compares_with_her_own_earlier_cost(self):
        def baby(after):
            return lambda kind, k: after if kind == "shift" and k >= 400 else 40
        for after, passes in ((30, True), (40, True), (42, True), (43, False)):
            gate = summarize(made_up(range(10), baby(after)), range(10))["gates"]["G5"]
            self.assertEqual(gate["passed"], passes, after)

    def test_shift_failures_fail_g5(self):
        data = made_up(range(10), lambda kind, k: 40,
                       lambda kind, k: kind == "shift" and 200 <= k < 202)
        self.assertFalse(summarize(data, range(10))["gates"]["G5"]["passed"])

    def test_selection_needs_eligibility(self):
        good = assess(made_up(range(3), lambda kind, k: 40), range(3))
        slow = assess(made_up(range(3), lambda kind, k:
                              50 if kind == "shift" and k >= 400 else 40), range(3))
        self.assertTrue(good["eligible"])
        self.assertFalse(slow["eligible"])
        base = dict(mechanism="change", hazard=0.001, threshold=0.999)
        self.assertIsNone(choose([{**base, **slow}]))
        self.assertTrue(choose([{**base, **slow}, {**base, **good}])["eligible"])


if __name__ == "__main__":
    unittest.main()
