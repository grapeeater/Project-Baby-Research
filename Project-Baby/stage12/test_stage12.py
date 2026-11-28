"""Tests use familiar families only. They never import s1-s3."""
import gzip
import json
import pickle
import tempfile
import unittest
from pathlib import Path

from stage11.env import MAX_ACTIONS
from stage12.learner import Choices, Learner, Relations, pair_id
from stage12.study import family, run_episode, run_lifetime, training_scene
from stage12.verify import check_file


class KnowledgeTest(unittest.TestCase):
    def test_only_facts_reach_certainty(self):
        relations = Relations()
        t = (1, 2, 3)
        relations.yes.add(pair_id(t, (0, 2, 3)))
        relations.stale = True
        for other in ((0, 1, 1), (2, 2, 3), (3, 3, 3)):
            self.assertTrue(0 < relations.probability(t, other) < 1)
        self.assertEqual(relations.probability(t, (0, 2, 3)), 1.0)
        relations.deny([pair_id(t, (2, 2, 3))])
        self.assertEqual(relations.probability(t, (2, 2, 3)), 0.0)

    def test_a_hypothesis_alone_never_rules_out_a_choice(self):
        learner = Learner("baby")
        rules = family("alpha", 50002)
        scene = training_scene(rules, "alpha", 50002, 1)
        learner.start(scene)
        zeros = (0,) * len(scene.targets)
        learner.observe(zeros, (0, 0), False)      # open targets have not been shown irrelevant
        self.assertEqual(learner.contexts[0].own, {})
        learner.observe((1,) + zeros[1:], (0, 1), False)   # it has advanced before: unblocked
        self.assertEqual(len(learner.contexts[0].own), 1)

    def test_arithmetic_choice_rule_generalises_from_a_few_facts(self):
        choices = Choices()
        right = lambda a: (a[0] + 3 * a[1] + 1) % 4
        facts = [(0, 0, 0), (1, 0, 2), (0, 1, 3), (2, 3, 1), (3, 2, 0), (1, 1, 1),
                 (2, 0, 3), (0, 3, 2), (3, 3, 3), (1, 2, 0)]
        for attrs in facts:
            choices.record((0, attrs), right(attrs), True)
        correct = sum(max(range(4), key=choices.scores(0, (a, b, c)).__getitem__)
                      == right((a, b, c)) for a in range(4) for b in range(4) for c in range(4))
        self.assertGreater(correct, 55)

    def test_checkpoint_round_trip_predicts_the_same(self):
        rules = family("beta", 50003)
        learner = Learner("baby")
        for i in range(40):
            run_episode(learner, rules, training_scene(rules, "beta", 50003, i), False,
                        MAX_ACTIONS)
        learner.relations.hypotheses()
        copy = pickle.loads(pickle.dumps(learner))
        for u in ((0, 0, 0), (1, 2, 3), (3, 1, 0)):
            self.assertAlmostEqual(copy.relations.probability((2, 2, 2), u),
                                   learner.relations.probability((2, 2, 2), u))


class VerifierTest(unittest.TestCase):
    def test_full_check_passes_and_catches_a_doctored_record(self):
        _, data = run_lifetime(("toddler", "alternate", 50004, "baby"))
        data.pop("checkpoint")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.json.gz"
            with gzip.open(path, "wt") as handle:
                json.dump(data, handle)
            result = check_file(path)
            self.assertEqual((result["false_rules"], result["false_facts"]), (0, 0))
            data["episodes"][3]["success"] = not data["episodes"][3]["success"]
            with gzip.open(path, "wt") as handle:
                json.dump(data, handle)
            with self.assertRaises(AssertionError):
                check_file(path)


if __name__ == "__main__":
    unittest.main()
