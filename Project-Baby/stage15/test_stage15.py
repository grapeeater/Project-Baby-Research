import unittest

from stage11.env import Scene
from stage12.learner import pair_id
from stage15.learner import Settling
from stage15.measure import checks, run


def learner_believing(beliefs):
    learner = Settling("baby")
    scene = Scene(((1, 1, 1), (0, 0, 0), (2, 2, 2)), (0,))
    for t in scene.targets:
        learner.contexts[0].own.update({(0, t): 1, (1, t): 1})
    learner._needs = lambda i, j: beliefs.get((i, j), 0.0)
    learner.start(scene)
    return learner, scene


class ChallengeTest(unittest.TestCase):
    def test_only_one_believed_prerequisite_is_left_open(self):
        learner, _ = learner_believing({(0, 1): 0.9, (0, 2): 0.9})
        first = learner.choose((0, 0, 0))
        self.assertIn(first[0], (1, 2))          # the other belief is completed first
        learner, _ = learner_believing({(0, 1): 0.9, (0, 2): 0.9})
        self.assertEqual(learner.choose((0, 2, 0))[0], 0)
        self.assertEqual(learner.challenge, (0, 2))

    def test_a_proven_prerequisite_is_never_challenged(self):
        learner, scene = learner_believing({(0, 1): 1.0})
        learner.relations.yes.add(pair_id(scene.targets[0], scene.targets[1]))
        self.assertEqual(learner.choose((0, 0, 0))[0], 1)
        self.assertIsNone(learner.challenge)


class MeasureTest(unittest.TestCase):
    def test_a_lifetime_reproduces_and_stores_nothing_false(self):
        first = run(("alpha", 72001, "new"))
        self.assertEqual(first, run(("alpha", 72001, "new")))
        self.assertEqual((first["false_rules"], first["false_facts"]), (0, 0))

    def test_checks_judge_only_well_sampled_levels(self):
        out = dict(new=dict(
            bands={"1": dict(n=50, stated=0.2, actual=1.0),
                   "3": dict(n=500, stated=0.95, actual=0.99)},
            unreachable_proven_probes=dict(confident=0.5, right=1.0), with_wrong_belief=0,
            reachable_lifetimes=240, tested_by_third=0.95, failed_per_episode=0.4,
            probe_success=1.0, false_knowledge=0))
        result = checks(out)
        self.assertTrue(result["S4"])
        self.assertFalse(result["S5"])


if __name__ == "__main__":
    unittest.main()
