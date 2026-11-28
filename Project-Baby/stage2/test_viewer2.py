"""Native desktop regressions for investigation choices and matched effects."""

import gzip
import hashlib
import json
import shutil
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from stage2_viewer import Stage2Viewer
from viewer import traces


def records():
    fields = dict(seed=31, method="baby", domain="parcel", scenario="fixture", stage="online",
                  episode=0, goal="deliver", observation={"reward": 4}, learned_bytes=199)
    yield fields | dict(kind="investigation", action="probe M", outcome={"fee": 1, "passed": True,
                       "belief_before": .4, "belief_after": .8}, success=None,
                       reason={"policy": "finite", "selected": "M", "probe_fee": 1,
                               "expected_benefit": 2., "net_benefit": 1.,
                               "evidence": {"M": 3}, "candidates": [{"badge": "M", "probability": .4,
                               "expected_benefit": 2., "net_benefit": 1.}]}, change=["M revised"])
    yield fields | dict(kind="production", action="route M", outcome={"fee": .5, "reward": 4.,
                       "net": 2.5, "success": True}, reason={"selected": 0, "options": []},
                       success=True, change=["M confirmed"])
    yield fields | dict(episode=1, kind="investigation", action="skip probe", outcome={"fee": 0},
                       success=None, change=[], reason={"selected": None, "candidates": [], "probe_fee": 1.})


class InvestigationViewerTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        self.root.withdraw()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.official = self.folder / "stage2" / "official"
        self.first = self.folder / "stage1" / "official"
        (self.official / "traces").mkdir(parents=True)
        self.first.mkdir(parents=True)
        self.app = Stage2Viewer(self.root, source=records, official=self.official, first_official=self.first)
        self.addCleanup(self.app.close)

    def detail(self):
        return self.app.choice_detail.get("1.0", "end")

    def test_live_controls_evidence_and_history(self):
        app = self.app
        app.buttons["Start"].invoke()
        app.buttons["Pause"].invoke()
        self.assertEqual(list(app.choices), [1])
        candidate = app.proposals.item(app.proposals.get_children()[0], "values")
        self.assertIn("40.00%", candidate)
        self.assertIn("Yes", candidate)
        self.assertIn("M revised", self.detail())
        self.assertNotIn("M confirmed", self.detail())
        app.speed.set("Fast")
        app.buttons["Start"].invoke()
        deadline = time.monotonic() + 2
        while app.session.state == "Running" and time.monotonic() < deadline:
            self.root.update()
        self.assertEqual(app.session.state, "Complete")
        self.assertEqual(list(app.choices), [1,3])
        app.move_choice(-1)
        self.assertIn("M confirmed", self.detail())
        self.assertIn('"net": 2.5', self.detail())
        self.assertNotIn("Matched offline replay", self.detail())
        app.show_raw_choice()
        self.assertEqual(app.action_table.selection(), ("1",))
        dest = self.folder / "saved.jsonl"
        with patch("viewer.filedialog.asksaveasfilename", return_value=str(dest)):
            app.buttons["Save trace…"].invoke()
        app.buttons["Reset"].invoke()
        self.assertFalse(app.choices)
        self.assertEqual(list(traces(dest)), list(records()))
        app.choose_stage(1)
        app.speed.set("1 action/s")
        app.start()
        app.pause()
        self.assertEqual(app.session.trace.page(0)[0]["stage"], "cold")
        app.stop()
        app.choose_stage(2)
        self.assertEqual(app.session.state, "Ready")

    def test_official_matched_intervention_stays_out_of_saved_copies(self):
        path = self.official / "traces" / "31-baby.jsonl.gz"
        with gzip.open(path, "wt", encoding="utf-8") as f:
            for row in records():
                f.write(json.dumps(row) + "\n")
        effect = {k: v for k, v in next(records()).items()
                  if k in ("seed", "method", "domain", "scenario", "episode", "kind")}
        effect.update(horizon=4, alternative_net=2.75, actual_net=4., difference=1.25)
        (self.official / "effects.json").write_text(json.dumps({"samples":[effect]}), encoding="utf-8")
        (self.official / "audit.json").write_text(json.dumps({"trace_hashes":{
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()}}),encoding="utf-8")
        self.app.load_trace(path)
        self.app.pause()
        self.assertIn("Matched offline replay", self.detail())
        self.assertIn('"alternative net": 2.75', self.detail())
        detached = self.folder / path.name
        shutil.copyfile(path, detached)
        self.app.load_trace(detached)
        self.app.stop()
        self.assertNotIn("Matched offline replay", self.detail())
        self.app.reset()
        self.assertTrue(path.exists())

    def test_two_formal_summary_schemas(self):
        f = self.official / "summary.json"
        f.write_text(json.dumps({"groups": [{"method": "baby", "domain": "stream", "stage":"shift",
                               "episodes": 12, "probe_rate": .125, "net_mean": 1.25}],
                               "decision": "retain", "resources": {}, "comparisons": []}), encoding="utf-8")
        self.app.choose_results(2)
        self.assertIn("probe_rate", self.app.group_table["columns"])
        row = self.app.group_table.item(self.app.group_table.get_children()[0], "values")
        self.assertIn("12.5%", row)
        self.assertIn("1.25", row)
        self.assertIn("retain", self.app.summary_text.get("1.0","end"))
        f = self.first / "summary.json"
        f.write_text(json.dumps({"protocol":"Stage I", "groups":[{"method":"cache","episodes":2}]}), encoding="utf-8")
        self.app.choose_results(1)
        self.assertNotIn("probe_rate", self.app.group_table["columns"])
        self.assertIn("Stage I", self.app.summary_text.get("1.0","end"))


if __name__ == "__main__":
    unittest.main()
