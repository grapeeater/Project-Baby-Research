"""Regression for the mixed-world search false alarm."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from stage18c.campaign_trace import trace
from stage18c.learner_campaign import EvidenceRouting, UnverifiedAdoptionSearch


class MixedSearchTests(unittest.TestCase):
    def test_near_runner_uses_requested_learner(self):
        from stage18c import dev_near
        from stage18c.learner_campaign import EstablishedTieBreak
        self.assertIsInstance(dev_near.make("tiebreak"), EstablishedTieBreak)
        with self.assertRaises(ValueError):
            dev_near.make("unknown")

    def test_narrow_guard_skips_non_adopted_memory(self):
        learner = UnverifiedAdoptionSearch()
        task = object()
        learner.searching = {"left": [0, learner.worlds[0]]}
        learner.stash = (0, None, [])
        with patch.object(learner, "_classify", return_value="mismatch") as classify:
            learner._settle(0, [task])
        classify.assert_called_once()
        self.assertEqual(learner.pend[0], [(task, "mismatch")])

    def test_candidate_stores_the_better_explanation_separately(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "trace.jsonl"
            trace(EvidenceRouting, output, 48)
            rows = [json.loads(line) for line in output.read_text().splitlines()]
        settled = rows[32]
        self.assertEqual(settled["home_before"], 1)
        self.assertNotEqual(settled["home_after"], settled["home_before"])
        self.assertIn("new", settled["events"])
        self.assertFalse(any(row["wrong"] for row in rows))

    def test_search_cannot_certify_a_previously_disputed_stretch(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "trace.jsonl"
            trace(UnverifiedAdoptionSearch, output, 48)
            rows = [json.loads(line) for line in output.read_text().splitlines()]
        self.assertEqual(rows[32]["home_after"], 1)
        self.assertIn("false alarm", rows[32]["events"])
        self.assertFalse(any(row["wrong"] for row in rows))
        self.assertFalse(any(event[0] == "verify_replay" and event[1] in (25, 26)
                             for row in rows for event in row["writes"]))
