import json
import tempfile
import unittest
from pathlib import Path

from analysis_results import paired_interval, summarize, world_upper_bound


def episode(method, seed, variant, stage):
    return dict(method=method, seed=seed, scenario="fixture", goal="A", stage=stage,
                domain=stage, episode=variant, variant=variant, cycle=0,
                oracle_feasible=variant == 0, oracle_fee=1 if variant == 0 else None,
                success=True if not variant else None, claimed=not variant, actions=2, probe_fee=1,
                decision_ns=[20, 40] if method == "baby" else [100, 200], peak_learned_bytes=64)


class ResultTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name)
        (self.path / "episodes").mkdir()
        (self.path / "resources").mkdir()
        self.protocol = dict(id="fixture", official_seeds=[1, 2], methods=["baby", "cache"],
                             family_bootstrap_draws=400)
        for method in self.protocol["methods"]:
            for seed in self.protocol["official_seeds"]:
                records = [episode(method, seed, v, s) for v in (0,1) for s in ("parcel", "parser")]
                file = self.path / "episodes" / f"{seed}-{method}.jsonl"
                file.write_text("".join(json.dumps(e) + "\n" for e in records), encoding="utf-8")
                for part in ["source", "transfer"]:
                    file = self.path / "resources" / f"{seed}-{method}-{part}.json"
                    file.write_text(json.dumps(dict(method=method, part=part, seed=seed, discovery_digest="abc",
                                                    learning_ns=2, fit_ns=3, rss_peak=101)), encoding="utf-8")

    def test_costs_abstention_and_paired_intervals(self):
        result = summarize(self.path, self.protocol, {"passed": True})
        self.assertTrue(result["comparative_gate_passed"])
        self.assertEqual(result["comparisons"][0]["interval95"], [-.8, -.8])
        baby = next(g for g in result["groups"] if g["method"] == "baby")
        self.assertEqual(baby["abstain_rate"], .5)
        self.assertEqual(baby["feasible_success_rate"], 1.)
        self.assertEqual(baby["impossible_abstain_rate"], 1.)
        self.assertEqual(baby["decision_p50_ms"], .00003)
        self.assertEqual(result["controller_gate"]["total_controller_ns"]["baby"], 8*60+4*5)
        self.assertEqual(result["resources"]["by_method"]["baby"]["rss_peak"], 101)
        self.assertTrue(all(row["all_identical"] for row in result["resources"]["discovery_equality_by_world"]))
        self.assertEqual(result["impossible_coverage"][0]["worlds_with_impossible_cases"], 2)
        self.assertAlmostEqual(world_upper_bound(0, 2), 1. - .05**.5)
        self.assertIsNone(world_upper_bound(0, 0))
        self.assertEqual(world_upper_bound(2, 2), 1.)
        self.assertAlmostEqual(world_upper_bound(1, 2), .95**.5)
        json.dumps(result, allow_nan=False)

    def test_missing_case_and_missing_worker_cannot_advance(self):
        f = self.path / "episodes" / "1-baby.jsonl"
        lines = f.read_text().splitlines()
        f.write_text("\n".join(lines[1:]), encoding="utf-8")
        (self.path / "resources" / "2-cache-transfer.json").unlink()
        result = summarize(self.path, self.protocol, {})
        self.assertFalse(result["comparative_gate_passed"])
        self.assertFalse(result["controller_gate"]["all_workers_present"])
        self.assertFalse(result["comparisons"][0]["all_cases_paired"])

    def test_bootstrap_resamples_whole_paired_worlds(self):
        point, interval = paired_interval([(20.,10.), (100.,100.)], 4000)
        self.assertAlmostEqual(point, 120/110 - 1)
        self.assertEqual(interval, [0.,1.])
        self.assertEqual(paired_interval([], 10), (None,None))


if __name__ == "__main__":
    unittest.main()
