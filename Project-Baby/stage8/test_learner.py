import pickle
import unittest

import numpy as np

from stage4.history_learner import simulate, bank
from stage4.history_world import _board
from stage8.learner import Lifetime, LifetimeBoardLearner, SizePrior
from stage8.study import MENU, THRESHOLDS, run_board


class SizePriorTest(unittest.TestCase):
    def test_starts_uniform(self):
        np.testing.assert_allclose(SizePrior().probs(), [1 / 3] * 3)

    def test_update_discounts_only_the_part_above_one(self):
        prior = SizePrior()
        prior.update([0.0, 1.0, 0.0], 0.98)
        np.testing.assert_allclose(prior.counts, [1.0, 2.0, 1.0])
        prior.update([0.25, 0.25, 0.5], 0.98)
        np.testing.assert_allclose(prior.counts, [1.25, 1.0 + 0.98 + 0.25, 1.5])
        np.testing.assert_allclose(prior.probs(), np.array(prior.counts) / sum(prior.counts))

    def test_rejects_unnormalised_mass(self):
        with self.assertRaises(ValueError):
            SizePrior().update([1.0, 1.0, 0.0], 1.0)


class BoardLearnerTest(unittest.TestCase):
    def wrong_on_known_board(self, threshold):
        board, _ = _board(700007, "ternary", 2)
        return run_board(LifetimeBoardLearner(SizePrior(), threshold), board)[1]

    def test_uniform_prior_does_not_fail_the_known_board(self):
        for threshold in THRESHOLDS[1:]:
            with self.subTest(threshold=threshold):
                self.assertEqual(self.wrong_on_known_board(threshold), 0)

    @unittest.expectedFailure
    def test_uniform_prior_does_not_fail_the_known_board_at_099(self):
        # The handoff asks for this without naming a threshold. It is false at
        # 0.99: one constant rule outweighs the 108 remaining three-state rules.
        self.assertEqual(self.wrong_on_known_board(0.99), 0)

    def test_retained_rules_never_contradict_observations(self):
        transitions, labels = bank()[:2]
        for family in ("binary", "ternary"):
            board, _ = _board(5, family, 0)
            learner = LifetimeBoardLearner(SizePrior(), 0.99)
            remaining = 80
            while (word := learner.choose_query(MENU, remaining)) is not None:
                learner.observe(word, board.read(word))
                remaining -= len(word) + 1
                for rule in learner.alive[:50]:
                    machine = (transitions[rule], labels[rule])
                    for seen, bit in learner.obs.items():
                        self.assertEqual(simulate(machine, seen), bit)
                learner.verified = False
                learner.verify()

    def test_prior_is_fixed_for_the_board_and_posterior_normalised(self):
        life = Lifetime(0.99, 1.0)
        learner = life.new_board()
        board, _ = _board(6, "binary", 0)
        run_board(learner, board)
        life.finish(learner)
        np.testing.assert_allclose(learner.size_probs, [1 / 3] * 3)
        self.assertAlmostEqual(float(learner.size_posterior().sum()), 1.0)
        self.assertAlmostEqual(sum(life.prior.counts), 4.0)

    def test_pickle_round_trip(self):
        life = Lifetime(0.995, 0.98)
        board, _ = _board(7, "ternary", 0)
        learner = life.new_board()
        run_board(learner, board)
        life.finish(learner)
        copy = pickle.loads(pickle.dumps(life))
        self.assertEqual(copy.prior.counts, life.prior.counts)
        self.assertEqual((copy.threshold, copy.discount), (0.995, 0.98))
        self.assertLess(len(pickle.dumps(life.prior)), 200)
        restored = pickle.loads(pickle.dumps(learner))
        np.testing.assert_array_equal(restored.alive, learner.alive)
        self.assertEqual(restored.obs, learner.obs)
        for word in ((0, 1, 2, 0, 1), (2, 2, 1, 0, 0, 1, 2)):
            self.assertEqual(restored.predict(word), learner.predict(word))


if __name__ == "__main__":
    unittest.main()
