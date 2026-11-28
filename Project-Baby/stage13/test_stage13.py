"""Tests use previously used or made-up worlds only. They never import f1-f8."""
import gzip
import json
import pickle
import tempfile
import unittest
from pathlib import Path

import numpy as np

from stage12.learner import TUPLES, pair_id
from stage13.learner import Learner, Tiered, induce, vote
from stage13.study import reach, run_lifetime
from stage13.verify import check_file

PAIRS = [i for i in range(4096) if i // 64 != i % 64]


def labelled(rule):
    truth = {i: rule(TUPLES[i // 64], TUPLES[i % 64]) for i in PAIRS}
    return [i for i in PAIRS if truth[i]], [i for i in PAIRS if not truth[i]], truth


class InductionTest(unittest.TestCase):
    def test_the_values_that_count_come_from_evidence(self):
        for rule in (lambda t, u: sum(t) - sum(u) == 1,          # one lower
                     lambda t, u: sum(u) > sum(t),               # greater
                     lambda t, u: 2 <= (t[0] + t[1]) - u[2] <= 4,    # a range
                     lambda t, u: (t[0] - u[1]) % 4 == 3):       # a residue
            yes, no, truth = labelled(rule)
            literals, tables, weights = induce(yes, no)
            self.assertTrue(len(literals))
            said = vote(literals, tables, weights, PAIRS) > 0.5
            np.testing.assert_array_equal(said, [truth[i] for i in PAIRS])

    def test_nothing_is_claimed_when_nothing_fits(self):
        yes, no, _ = labelled(lambda t, u: (t[0] * u[0] + t[1] * u[2]) % 3 == 1)
        self.assertEqual(len(induce(yes, no)[0]), 0)

    def test_explanations_never_become_facts(self):
        relations = Tiered()
        relations.yes.add(pair_id((1, 1, 1), (0, 0, 0)))
        relations.stale = True
        for other in ((2, 2, 2), (0, 1, 0), (3, 0, 0)):
            self.assertTrue(0 < relations.probability((1, 1, 1), other) < 1)
        self.assertEqual(len(relations.no), 0)


class RunTest(unittest.TestCase):
    def test_checker_separates_the_two_languages(self):
        self.assertEqual(reach(("s2", 60001))[1], dict(previous=False, current=True))
        self.assertTrue(reach(("alpha", 70001))[1]["previous"])

    def test_replay_and_checkpoint(self):
        _, data = run_lifetime(("s2", "stable", 70004, "baby"))
        saved = data.pop("checkpoint")
        learner = pickle.loads(saved)
        self.assertIsInstance(learner, Learner)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.json.gz"
            data["arm"] = "conventional"       # check without the saved-checkpoint file
            _, other = run_lifetime(("s2", "stable", 70004, "conventional"))
            other.pop("checkpoint")
            with gzip.open(path, "wt") as handle:
                json.dump(other, handle)
            result = check_file(path)
            self.assertEqual((result["false_rules"], result["false_facts"]), (0, 0))


if __name__ == "__main__":
    unittest.main()
