import pickle
import unittest

import numpy as np

from stage4.history_learner import bank, simulate, words
from .learner import Learner, _behavior_distances, _CostTree, shared_bytes


class EvidenceLearnerTests(unittest.TestCase):
    def test_query_separates_affordable_plausible_rivals_after_one_read(self):
        model = Learner()
        menu = words(3)
        q = model.choose_query(menu, 80)
        self.assertEqual(q, ())
        model.observe(q, 1)
        nxt = model.choose_query(menu, 9)
        self.assertIsNotNone(nxt)
        self.assertNotIn(nxt, model.obs)
        self.assertLessEqual(len(nxt) + 1, 9)
        _, _, _, response, lookup, _ = bank()
        support = set(response[lookup[nxt], model.alive].tolist())
        self.assertEqual(support, {0, 1})
        self.assertIsNone(model.choose_query(menu, 1))
        self.assertLess(shared_bytes(), 16_000_000)

    def test_every_candidate_agrees_with_all_purchased_sequences(self):
        model = Learner()
        sample = {(): 1, (0,): 0, (0, 0): 1, (0, 1): 1, (1, 1): 1}
        for w, y in sample.items():
            model.observe(w, y)
        model.learned_state()
        t, y, _, response, lookup, _ = bank()
        expected = np.arange(len(t))
        for word, bit in sample.items():
            expected = expected[response[lookup[word], expected] == bit]
        self.assertEqual(model.alive.tolist(), expected.tolist())
        for word, bit in sample.items():
            self.assertEqual(model.predict(word), bit)
        for word in words(4):
            supported = {simulate((t[i], y[i]), word) for i in expected}
            if len(supported) == 1:
                self.assertEqual(model.predict(word), next(iter(supported)))
        copy = pickle.loads(pickle.dumps(model, protocol=5))
        self.assertEqual(copy.learned_state(), model.learned_state())
        self.assertEqual(copy.choose_query(words(3), 50), model.choose_query(words(3), 50))

    def test_future_cost_search_matches_exhaustive_query_orders(self):
        # Four rules. The cheap singleton tests have different prices. Evaluate
        # each possible adaptive experiment tree by a separate recursion.
        menu = [(), (0,), (1,), (0, 0), (1, 1, 1)]
        rows = np.array([[1, 0, 0, 0], [0, 1, 0, 1], [0, 1, 1, 0],
                         [1, 0, 0, 1], [0, 1, 0, 0]], dtype=np.uint8)
        weights = np.array([1., 2., 3., 4.])
        def oracle(survivors):
            if len(survivors) == 1:
                return [(0., None)]
            total = sum(weights[j] for j in survivors)
            options = []
            for i, word in enumerate(menu):
                branches = [{j for j in survivors if rows[i, j] == bit} for bit in (0, 1)]
                if not all(branches):
                    continue
                expected = len(word) + 1
                for branch in branches:
                    expected += (sum(weights[j] for j in branch) / total) * min(oracle(branch))[0]
                options.append((expected, word))
            return options
        opt = oracle(set(range(4)))
        choice, _, cost = _CostTree(rows, menu, weights).select()
        self.assertAlmostEqual(cost, min(opt)[0])
        self.assertIn(choice, [word for price, word in opt if abs(price - cost) < 1e-12])

    def test_geometric_disagreement_matches_direct_finite_prefix_probability(self):
        t, y, size = bank()[:3]
        leader, *rivals = np.flatnonzero(size == 2)[::25].tolist()
        expected = []
        for rival in rivals:
            pairs = {(0, 0): 1.}
            error = 0.
            for _ in range(120):
                next_pairs = {}
                for (s, z), mass in pairs.items():
                    error += mass / 8 * (y[leader, s] != y[rival, z])
                    for a in (0, 1, 2):
                        key = (t[leader, s, a], t[rival, z, a])
                        next_pairs[key] = next_pairs.get(key, 0.) + mass * (7 / 24)
                pairs = next_pairs
            expected.append(error)
        np.testing.assert_allclose(_behavior_distances(leader, np.array(rivals)), expected, atol=2e-7)

    def test_deployment_rejects_corrupted_rules_even_on_previously_paid_words(self):
        model = Learner()
        model.observe((), 1)
        labels = bank()[1]
        model.alive = np.flatnonzero(labels[:, 0] == 0)[:1]
        with self.assertRaisesRegex(ValueError, 'contradicts'):
            model.predict(())

    def test_evidence_can_force_a_rule_beyond_the_small_machine_index(self):
        model = Learner()
        # A one-button four-cycle, with its first bright lamp after three
        # presses, separates prefixes that every three-state rule must merge.
        sample = {(0,) * i: int(i % 4 == 3) for i in range(9)}
        sample.update({(1,): 1, (1, 0): 0})
        for word, bit in sample.items():
            model.observe(word, bit)
        learned = model.learned_state()
        self.assertEqual(learned['surviving_ids'], [])
        self.assertGreater(len(learned['fallback_machines']), 0)
        for machine in learned['fallback_machines']:
            self.assertGreater(len(machine[1]), 3)
            self.assertTrue(all(simulate(machine, w) == y for w, y in sample.items()))
        self.assertTrue(all(model.predict(w) == y for w, y in sample.items()))
        self.assertEqual(model.public_report()['verified_observations'], len(sample))


if __name__ == '__main__':
    unittest.main()
