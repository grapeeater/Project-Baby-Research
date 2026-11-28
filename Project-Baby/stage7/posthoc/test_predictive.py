import unittest

from stage4.history_learner import simulate, words
from stage7.learner import Learner


class PredictiveExperimentTests(unittest.TestCase):
    def test_paid_actions_preserve_all_observations(self):
        machine = (((1, 0, 0), (0, 1, 0)), (0, 1))
        model = Learner("hybrid")
        menu = words(4)
        remaining = 80
        choices = []
        while remaining:
            word = model.choose_query(menu, remaining)
            if word is None:
                break
            self.assertIn(word, menu)
            self.assertNotIn(word, model.obs)
            self.assertLessEqual(len(word) + 1, remaining)
            choices.append(word)
            model.observe(word, simulate(machine, word))
            remaining -= len(word) + 1
        self.assertGreater(len(choices), 0)
        model.verify()
        for word, answer in model.obs.items():
            self.assertEqual(model.predict(word), answer)
        self.assertEqual(model.public_report()["verified_observations"], len(choices))


if __name__ == "__main__":
    unittest.main()
