import unittest

from stage11.env import Scene
from stage12.learner import TUPLES, pair_id
from stage15b.learner import CLEAR, EVIDENCE, Knowing
from stage15b.measure import run, same_behaviour


def knowing_equal_first_values():
    """Every proven prerequisite shares the first attribute: u0 == t0."""
    learner = Knowing("baby")
    proven = [(t, u) for t in TUPLES for u in TUPLES if t != u and t[0] == u[0]]
    for t, u in proven[::7][:120]:
        learner.relations.yes.add(pair_id(t, u))
    return learner


class ResemblanceTest(unittest.TestCase):
    def test_a_pair_breaking_a_shared_pattern_does_not_resemble(self):
        learner = knowing_equal_first_values()
        like, unlike = learner.resembles([pair_id((1, 0, 2), (1, 3, 0)),
                                          pair_id((1, 0, 2), (2, 3, 0))])
        self.assertTrue(like)
        self.assertFalse(unlike)

    def test_too_few_proofs_claim_nothing(self):
        learner = Knowing("baby")
        scene = Scene(((0, 0, 0), (1, 1, 1), (2, 2, 2)), (0,))
        self.assertLess(len(learner.relations.yes), EVIDENCE)
        self.assertFalse(learner.nothing_missing(scene, {0}))

    def test_one_resembling_unchecked_pair_keeps_her_unsure(self):
        learner = knowing_equal_first_values()
        scene = Scene(((1, 0, 2), (1, 3, 0), (2, 2, 2)), (0,))
        suspect = pair_id(scene.targets[0], scene.targets[1])
        learner.relations.yes.discard(suspect)
        self.assertFalse(learner.nothing_missing(scene, {0}))
        learner.relations.no.add(suspect)
        self.assertTrue(learner.nothing_missing(scene, {0}))


class StatedTest(unittest.TestCase):
    def test_complete_knowledge_has_no_size_penalty_and_forgets_old_outcomes(self):
        learner = Knowing("baby")
        learner.record[CLEAR] = [(False, 3)] * 30 + [(True, 5)] * 30
        self.assertEqual(learner.stated(CLEAR, 5), learner.stated(CLEAR, 9))
        self.assertGreater(learner.stated(CLEAR, 7), 0.6)


class BehaviourTest(unittest.TestCase):
    def test_she_acts_exactly_as_the_stage_xv_learner(self):
        rows = [run(("g4", 72001, arm)) for arm in ("previous", "new")]
        self.assertTrue(same_behaviour(rows))
        self.assertEqual(rows[1]["false_facts"], 0)


if __name__ == "__main__":
    unittest.main()
