import unittest

from .diagnostics import Diagnostics, expected_brier


def record(i, condition, truth, *, before=.8, after=.6, paid=False, updated=False):
    key = dict(seed=-111, domain="parcel", condition=condition, job=i)
    q = {"a":truth, "b":.5}
    changes = [dict(badge="a",passed=False,before=before,after=after)]
    probes = ["b","a"] if paid else []
    observed = [True,False] if paid else []
    if paid:
        changes = [dict(badge="b",passed=True,before=.4,after=.5),
                   dict(badge="a",passed=False,before=.75,after=before),*changes]
    r = key | dict(route="a", success=False, probes=probes,outcomes=observed, changes=changes,
               public=dict(probe_fee=.04), fee=len(probes)*.04, net=-.08,
               first_reason=dict(beliefs={"a":before,"b":.5},selected=probes[0] if paid else None),
               second_reason=dict(selected="a" if paid else None),
               strategy="cross" if paid else "single",horizon=5 if paid else 2,
               learning=dict(updated=updated, prediction_before=.5,prediction_after=.55,
                             block_return=.6,blocks_for_strategy=1))
    g = key | dict(target="a",q=q,changes=[1] if condition=="switching" else [])
    return r,g


class BehaviorDiagnosticsTests(unittest.TestCase):
    def test_stable_failure_and_true_shift_separated(self):
        stats = Diagnostics({"source":512,"heldout":128})
        stats.accept(*record(0,"stable",.8))
        stats.accept(*record(0,"switching",.8))
        stats.accept(*record(1,"switching",.2,paid=True,updated=True))
        result=stats.result()
        def target(phase):
            return next(r for r in result["noise_and_drift"] if r["phase"]==phase
                and r["observation"]=="fail" and r["role"]=="target" and r["source"]=="production")
        stable, changed = target("stable"),target("switch_first8")
        self.assertAlmostEqual(stable["mean_brier_after"]-stable["mean_brier_before"],.04)
        self.assertAlmostEqual(changed["mean_brier_after"]-changed["mean_brier_before"],-.20)
        self.assertEqual(changed["moved_in_new_direction"],1)
        self.assertAlmostEqual(expected_brier(.5,.1),.25)
        routine=next(r for r in result["actual_routines"] if r["condition"]=="switching")
        self.assertEqual((routine["horizon_switches"],routine["two_test_sequences"],routine["second_after_pass"]),
                         (1,1,1))
        self.assertEqual(result["strategy_fit"][0]["toward_observed_block_return"],1)
        self.assertEqual(result["examples"]["first_heldout_paid_test"]["probe"],"b")

    def test_wrong_receipt_is_not_a_learner_observation(self):
        stats = Diagnostics({"source":512,"heldout":128})
        row,truth = record(0,"stable",.8,paid=True)
        row["changes"][1]["passed"]=True
        with self.assertRaises(ValueError):
            stats.accept(row,truth)
