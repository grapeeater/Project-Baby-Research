"""The native follow window reads only local records and verified effects."""
import gzip
import hashlib
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path

from stage3_viewer import FollowWindow, effect_type


def write(path, obj):
    temp = path.with_suffix(".writing")
    temp.write_text(json.dumps(obj), encoding="utf8")
    temp.replace(path)


def job(i, dev=False):
    return dict(state="running", development=dev, completed_workers=1, total_workers=8,
            seed=-90, method="baby", domain="stream", condition="delayed", job=i,
            strategy="cross_surprise", horizon=5, probes=["x","y"], outcomes=[False,True],
            success=True, fee=.06, net=.75, route="y",
            second_reason={"criterion":"positive expected benefit after fee","guard":"surprise",
                           "first_outcome_probability":.20,"net_benefit":.05},
            changes=[dict(badge="x",before=.6,after=.4,passed=False)],
            reason=dict(strategy="cross_surprise",
            evidence={"cross_surprise":3}, criterion="positive expected benefit after fee",
            expected_benefit=.09), learning=dict(updated=True,jobs=8,block_return=.65,
            prediction_before=.5,prediction_after=.57))


def sample(classification="harmful"):
    return dict(seed=-90, method="baby", domain="stream", condition="delayed", job=7,
            strategy="cross_surprise", paid=.06, classification=classification,
            horizons={str(k):dict(actual=.6,alternative=.8,difference=-.2) for k in (1,4,12)})


class FollowTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.withdraw()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.results = Path(self.tmp.name)
        self.out = self.results/"official"
        self.out.mkdir()
        (self.out/"traces").mkdir()
        (self.results/"development").mkdir()
        self.app = FollowWindow(self.root, self.results, interval=100000)
        self.addCleanup(self.app.close)

    def refresh(self):
        self.root.after_cancel(self.app.timer)
        self.app.poll()

    def test_wait_pause_and_plain_english_job_history(self):
        self.assertIn("Waiting to start", self.app.status.get())
        write(self.out/"live.json", job(0))
        self.refresh()
        body = self.app.story.get("1.0","end")
        for phrase in ("Streaming parser", "5 jobs", "Reader x failed", "Reader y passed", "0.75",
                       "3 previous", "0.57", "surprise condition", "60.0% to 40.0%"):
            self.assertIn(phrase,body)
        self.app.toggle_pause()
        write(self.out/"live.json", job(7))
        self.refresh()
        self.assertEqual(len(self.app.history),1)
        self.app.toggle_pause()
        self.assertEqual(len(self.app.history),2)
        self.app.browse(-1)
        self.assertIn("job 0",self.app.story.get("1.0","end"))
        self.app.latest()
        self.assertIn("job 7",self.app.story.get("1.0","end"))
        self.app.jump_text.set("1")
        self.app.jump()
        self.assertIn("job 0",self.app.story.get("1.0","end"))
        self.assertFalse(self.app.samples)
        self.app.run.set("Development rehearsal")
        self.app.reset_source()
        self.assertIn("Development rehearsal",self.app.status.get())
        self.assertFalse(self.app.history)

    def finish(self, wrong_hash=False):
        group = dict(method="baby",domain="stream",condition="delayed",jobs=10,
                     success_rate=.7,net_mean=.2,probe_fees=1.2,decision_p95_ms=.32,learned_bytes=1900)
        row = dict(method="baby",domain="stream",condition="delayed",strategy="cross_close",count=8,
                   early=2,late=6,mean_realized=.4)
        write(self.out/"summary.json", dict(groups=[group], learning=[row],comparisons=[],decision={"advance":False}))
        write(self.out/"effects.json", {"samples":[sample()]})
        write(self.out/"status.json",{"state":"complete"})
        self.refresh()
        self.assertFalse(self.app.verified)
        fingerprint = hashlib.sha256((self.out/"effects.json").read_bytes()).hexdigest()
        write(self.out/"audit.json",{"status":"passed", "effects_sha256":"wrong" if wrong_hash else fingerprint})
        self.refresh()

    def test_audit_transition_matched_effect_and_exact_job(self):
        self.finish()
        self.assertTrue(self.app.verified)
        self.assertEqual(self.app.tabs.select(),str(self.app.comparison))
        self.assertIn("remains a newborn",self.app.report.get("1.0","end"))
        self.assertEqual(len(self.app.strategy_table.get_children()),1)
        body = self.app.effect_body.get("1.0","end")
        self.assertIn("After 12 jobs",body)
        self.assertIn("Harmful",body)
        path = self.out/"traces"/"-90-baby.jsonl.gz"
        with gzip.open(path,"wt",encoding="utf8") as f:
            for i in (2,7):
                f.write(json.dumps(job(i))+"\n")
        self.app.inspect_effect_job()
        self.assertEqual(self.app.history_pos,1)
        self.assertIn("job 7",self.app.story.get("1.0","end"))

    def test_tamper_and_no_unverified_examples(self):
        self.finish(wrong_hash=True)
        self.assertFalse(self.app.verified)
        self.assertFalse(self.app.sample_table.get_children())
        self.assertIn("hash does not match",self.app.progress.get())
        self.assertEqual(effect_type(sample("wasted_fee")),"Wasteful")
        self.assertEqual(effect_type(sample("beneficial")),"Helpful")


if __name__ == "__main__":
    unittest.main()
