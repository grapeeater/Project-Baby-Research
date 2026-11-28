import pickle
import unittest

import numpy as np

from stage4.history_learner import bank, simulate, words
from .learner import Learner, shared_bytes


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
