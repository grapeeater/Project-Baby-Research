"""Tests use previously used or made-up worlds only. They never import g1-g8."""
import gzip
import json
import tempfile
import unittest
from pathlib import Path

from stage11.env import MAX_ACTIONS, Scene
from stage12 import study as xii
from stage12.learner import TUPLES, pair_id
from stage14.learner import Testing
from stage14.study import family, run_lifetime
from stage14.verify import check_file


class ChallengeTest(unittest.TestCase):
    def test_a_strong_belief_is_challenged_and_only_proof_is_obeyed(self):
        learner = Testing("baby")
        scene = Scene(((1, 1, 1), (0, 0, 0)), (0,))
        learner.contexts[0].own.update({(0, (1, 1, 1)): 1, (1, (1, 1, 1)): 1})
        learner._needs = lambda i, j: 0.99
        learner.start(scene)
        self.assertEqual(learner.choose((0, 0))[0], 0)        # try the target despite 0.99
        learner.relations.yes.add(pair_id((1, 1, 1), (0, 0, 0)))
        learner.start(scene)
        self.assertEqual(learner.choose((0, 0))[0], 1)        # proven: do it first

    def test_after_one_failed_challenge_beliefs_are_followed(self):
        learner = Testing("baby")
        scene = Scene(((1, 1, 1), (0, 0, 0)), (0,))
        learner.contexts[0].own.update({(0, (1, 1, 1)): 1, (1, (1, 1, 1)): 1})
        learner._needs = lambda i, j: 0.99
        learner.start(scene)
        learner.observe((0, 0), (0, 0), False)
        self.assertEqual(learner.choose((0, 0))[0], 1)

    def test_the_audited_failure_is_fixed_and_nothing_false_is_stored(self):
        rules = family("alpha", 80010)
        learner, seen, false = Testing("baby"), set(), 0
        for i in range(150):
            scene = xii.training_scene(rules, "alpha", 80010, i)
            false += xii.run_episode(learner, rules, scene, False, MAX_ACTIONS)["false_rules"]
        wrong = sum((learner.relations.probability(t, u) > 0.5) != rules.requires(t, u)
                    for t in TUPLES for u in TUPLES if t != u)
        self.assertEqual((wrong, false, xii.false_facts(rules, learner.relations)), (0, 0, 0))


class ReplayTest(unittest.TestCase):
    def test_a_lifetime_replays(self):
        _, data = run_lifetime(("toddler", "alternate", 71002, "baby"))
        data.pop("checkpoint")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.json.gz"
            with gzip.open(path, "wt") as handle:
                json.dump(data, handle)
            result = check_file(path)
            self.assertEqual((result["false_rules"], result["false_facts"]), (0, 0))


if __name__ == "__main__":
    unittest.main()
