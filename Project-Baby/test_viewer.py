"""Regression checks for desktop controls and lossless recorded-trace replay."""

import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from viewer import PAGE, Session, Viewer, traces


def events(count):
    for n in range(count):
        yield {"stage": "fixture", "domain": "unit", "scenario": "test", "method": "fixture",
               "episode": n, "goal": "test", "observation": {"public": n}, "action": "inspect",
               "outcome": {"reported": n}, "reason": {"estimated_cost": n},
               "change": [f"evidence {n}"], "learned_bytes": n,
               "success": [None, True, False][n % 3]}


class SessionTests(unittest.TestCase):
    def test_history_pages_pause_stop_reset_and_saved_trace(self):
        count = PAGE * 2 + 3
        items = list(events(count))
        session = Session(lambda: iter(items))
        self.addCleanup(session.close)
        session.start()
        session.step()
        session.pause()
        self.assertIsNone(session.step())
        self.assertEqual(session.trace.count, 1)
        session.start()
        while session.state == "Running":
            session.step()
        self.assertEqual(session.state, "Complete")
        self.assertEqual(session.trace.page(1), items[PAGE:PAGE * 2])
        self.assertEqual(session.trace.page(2), items[-3:])
        self.assertEqual(session.trace.page(3), [])
        self.assertEqual(len(session.trace.changes), 100)
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "saved.jsonl"
            session.trace.save(dest)
            session.reset()
            self.assertEqual(session.trace.count, 0)
            self.assertEqual(list(traces(dest)), items)


class DesktopTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        self.root.withdraw()
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.app = Viewer(self.root, source=lambda: events(3), official=Path(self.folder.name))
        self.addCleanup(self.app.close)

    def test_buttons_and_playback_show_real_evidence(self):
        self.app.buttons["Start"].invoke()
        self.app.buttons["Pause"].invoke()
        self.assertIsNone(self.app.tick_id)
        self.assertEqual(self.app.session.state, "Paused")
        self.assertIn('"public": 0', self.app.detail.get("1.0", "end"))
        self.app.buttons["Start"].invoke()
        self.app.buttons["Stop"].invoke()
        self.assertTrue(self.app.buttons["Start"].instate(["disabled"]))
        dest = Path(self.folder.name) / "sample.jsonl"
        with patch("viewer.filedialog.asksaveasfilename", return_value=str(dest)):
            self.app.buttons["Save trace…"].invoke()
        self.assertEqual(len(list(traces(dest))), 2)
        self.app.buttons["Reset"].invoke()
        self.assertEqual(self.app.session.trace.count, 0)
        self.app.load_trace(dest)
        self.assertEqual(self.app.session.trace.page(0)[0], next(events(1)))
        self.app.speed.set("Fast")
        self.app.pause()
        self.app.start()
        self.assertEqual(self.app.session.state, "Complete")
        self.assertEqual(self.app.session.trace.count, 2)
        self.assertIn("evidence 1", self.app.discovery.get("1.0", "end"))
        self.assertIn("1 / 1", self.app.scores.item(self.app.scores.get_children()[0], "values"))
        self.app.reset()
        self.assertTrue(dest.is_file())
        self.app.use_live()
        self.assertIsNone(self.app.trace_path)

    def test_formal_groups_table(self):
        path = Path(self.folder.name) / "summary.json"
        path.write_text(json.dumps({"groups": [{"method": "cache", "stage": "heldout",
                                                "domain": "puzzle", "success_rate": 0.75,
                                                "episodes": 4, "peak_learned_bytes": 2048}],
                                    "qualification": {"disagreements": 0}}), encoding="utf-8")
        self.app.load_results(path)
        row = self.app.group_table.item(self.app.group_table.get_children()[0], "values")
        self.assertIn("75.0%", row)
        self.assertIn("2,048", row)
        self.assertIn('"disagreements": 0', self.app.summary_text.get("1.0", "end"))


if __name__ == "__main__":
    unittest.main()
