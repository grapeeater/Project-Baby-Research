from dataclasses import asdict, fields
import unittest
from unittest.mock import patch

from .public import Option, Task
from .world import CONDITIONS, FALLBACK, HIGH, LOW, World


class PairedWorldTests(unittest.TestCase):
    def setUp(self):
        # Reserved negative unit-test fixture, outside the registered study.
        self.world = World(-5008)

    def test_public_fields_and_schedules(self):
        self.assertEqual([f.name for f in fields(Task)], ["options", "probe_fee", "reward"])
        self.assertEqual([f.name for f in fields(Option)], ["badge", "fee"])
        for domain in ("stream", "parcel"):
            seen_ranks = set()
            for i in range(120):
                baseline = self.world.round(domain, "stable", i)
                for other in ("sudden", "noisy", "gradual", "recurrence"):
                    challenge = self.world.round(domain, other, i)
                    self.assertEqual(asdict(challenge.task), asdict(baseline.task))
                labels = [o.badge for o in baseline.task.options]
                self.assertEqual(set(labels), set(baseline.probabilities))
                seen_ranks.add(labels.index(baseline.target_badge))
            self.assertEqual(seen_ranks, {0,1})

    def test_source_and_transfer_labels(self):
        def labels(domain, condition):
            return set(self.world.round(domain, condition, 0).probabilities)
        known = labels("parcel", "source")
        self.assertEqual(known, labels("parcel", "stable"))
        all_sets = [known, labels("stream", "stable"), labels("parcel", "novel"), labels("stream", "novel")]
        self.assertEqual(8, len(set.union(*all_sets)))
        for condition in ("stable", "sudden", "gradual", "recurrence"):
            episode = self.world.round("parcel", condition, 0)
            self.assertEqual(LOW, episode.probabilities[episode.target_badge])
        end = self.world.round("parcel", "source", 159)
        self.assertEqual(LOW, end.probabilities[end.target_badge])

    def test_private_law_and_sentinel(self):
        for condition in (*CONDITIONS, "source"):
            length = 160 if condition == "source" else 120
            trials = [self.world.round("parcel", condition, i) for i in range(length)]
            target = trials[0].target_badge
            fixed = next(b for b in trials[0].probabilities if b != target)
            points = trials[0].change_points
            self.assertTrue(all(i % 10 for i in points))
            self.assertTrue(all(ep.change_points == points for ep in trials))
            self.assertTrue(all(ep.probabilities[fixed] == FALLBACK for ep in trials))
            self.assertTrue(all(0 < p < 1 for ep in trials for p in ep.probabilities.values()))
            onsets = [i for i in range(1, length)
                      if abs(trials[i].probabilities[target]-trials[i-1].probabilities[target])>1e-12]
            expected = list(range(points[0],points[0]+30)) if condition == "gradual" else list(points)
            self.assertEqual(expected, onsets)
            if condition in ("sudden", "gradual", "recurrence"):
                self.assertAlmostEqual(trials[-1].probabilities[target], HIGH)
            for start in range(0,length-11,12):
                block = trials[start:start+12]
                self.assertEqual(sum(e.sentinel for e in block), 1)
                protected = next(e for e in block if e.sentinel)
                option = {o.badge:o for o in protected.task.options}
                reward = protected.task.reward
                self.assertGreater(FALLBACK*reward-option[fixed].fee, reward-option[target].fee)

    def test_common_potential_outcomes_and_independent_diagnostic(self):
        combinations = set()
        for i in range(120):
            ep = self.world.round("parcel","noisy",i)
            badge = ep.target_badge
            idx = next(j for j,o in enumerate(ep.task.options) if o.badge == badge)
            matched = self.world.round("parcel","noisy",i)
            checked = ep.probe(badge)
            actual, details = ep.execute(idx)
            unchecked, alternative = matched.execute(idx)
            self.assertEqual(actual, unchecked)
            self.assertEqual(details["reading"], alternative["reading"])
            self.assertEqual((5,4), (details["total_ticks"], alternative["total_ticks"]))
            self.assertEqual(details["route_fee"], alternative["route_fee"])
            combinations.add((checked, actual))
        self.assertEqual(combinations, {(False,False),(False,True),(True,False),(True,True)})

    def test_concrete_operations_and_low_level_binding(self):
        for domain in ("stream", "parcel"):
            retained = set()
            results = set()
            for i in range(12):
                for index in (0,1):
                    ep = self.world.round(domain,"noisy",i)
                    result, log = ep.execute(index)
                    self.assertEqual(log["reader_badge"], ep.task.options[index].badge)
                    self.assertEqual(log["route_fee"], ep.task.options[index].fee)
                    self.assertEqual(4, len(log["actions"]))
                    self.assertIn(log["reading"], ("0","1"))
                    self.assertEqual(log["output"], "out"+log["reading"])
                    self.assertEqual(result, log["reading"] == str(ep._payload))
                    if domain == "stream":
                        a,b = ep._numbers
                        expected = f"2001-{a:02}-{b:02}" if log["reading"]=="0" else f"2001-{b:02}-{a:02}"
                        self.assertEqual(log["parsed_date"], expected)
                        self.assertEqual(log["retained_bytes"], 3 if log["actions"][0]=="consume+retain" else 0)
                    retained.add(log["retained_bytes"])
                    results.add(result)
                    # The transferred binding actually determines the output.
                    with patch("stage2.world.binding", return_value={"0":"out1", "1":"out0"}):
                        opposite = self.world.round(domain,"noisy",i).execute(index)[0]
                    self.assertNotEqual(opposite, result)
            self.assertEqual(results, {True,False})
            self.assertEqual(retained, {0,3} if domain=="stream" else {0})

    def test_interaction_limits(self):
        ep = self.world.round("stream","recurrence",0)
        with self.assertRaises(ValueError):
            ep.probe("not-offered")
        ep.probe(ep.task.options[1].badge)
        with self.assertRaises(ValueError):
            ep.probe(ep.task.options[0].badge)
        for invalid in (-1,2,None,True):
            with self.assertRaises(ValueError):
                ep.execute(invalid)
        ep.execute(0)
        with self.assertRaises(ValueError):
            ep.execute(1)
        with self.assertRaises(ValueError):
            ep.probe(ep.task.options[1].badge)
        for index in (-1,120):
            with self.assertRaises(ValueError):
                self.world.round("parcel","sudden",index)
        with self.assertRaises(ValueError):
            self.world.round("stream","source",0)


if __name__ == "__main__":
    unittest.main()
