import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from .analysis import ABLATIONS, CONTROLS, RETENTION, analyze, comparison, recovery


class RegisteredStatisticsTests(unittest.TestCase):
    def test_strongest_control_reselected_in_resamples(self):
        # Each fixed control ties Baby on the full cohort. In same-world
        # resamples a different specialist can beat Baby by one point.
        result = comparison([[1.,0.,2.],[1.,2.,0.]],1000,77)
        self.assertEqual(result["effect"],0.)
        self.assertEqual(result["interval95"],[-1.,0.])
        self.assertEqual(comparison([[.5,.4],[.4,.3]],100,2)["worlds"],2)

    def test_recovery_uses_same_public_menu_and_counts_censoring(self):
        rows = []
        for i in range(14):
            q = {"a":.8 if i<3 or i>=11 else .2, "b":.5}
            price_b = .9 if i in (4,13) else 0.
            rows.append(dict(seed=-1, method="fixture", domain="parcel", changes=[3,11], job=i,
                             public=dict(reward=1.,options=[dict(badge="a",fee=0.),dict(badge="b",fee=price_b)]),
                             q=q, route="a" if i in (3,4) or i>=11 else "b"))
        first, later = recovery(rows)
        self.assertEqual((first["eligible_menus"],first["lag"],first["evaluable"]),(7,6,True))
        self.assertEqual((later["eligible_menus"],later["lag"],later["evaluable"]),(2,None,False))
        for r in rows:
            r["route"] = "a"
        first = recovery(rows)[0]
        self.assertEqual((first["lag"],first["restricted_lag"]),(None,8))

    def test_complete_synthetic_accounting_includes_source_once_excludes_retention(self):
        conditions = ["stable","delayed","coupled","switching"]
        methods = ["baby", *CONTROLS, *ABLATIONS]
        protocol = dict(id="synthetic", domains=["parcel","stream"], conditions=conditions, methods=methods,
                        source_jobs=8, jobs=8, retention_jobs=8, block=8, memory=10000,
                        process_bytes=20000, bootstrap_draws=20,bootstrap_seed=4)
        with TemporaryDirectory() as folder:
            path=Path(folder)
            for d in ("ledgers","resources"):
                (path/d).mkdir()
            (path/"manifest.json").write_text(json.dumps(dict(seeds=[-9],protocol=protocol)))
            for method in methods:
                tag = f"-9-{method}"
                meter=dict(peak_learned_bytes=200,parked_peak_bytes=1110,process_peak_bytes=12000,
                           cpu_s=.1,wall_s=.3,checkpoint_bytes=80,decision_ns=100,learn_ns=50)
                (path/"resources"/f"{tag}.json").write_text(json.dumps(meter))
                branches = [("parcel",c) for c in ("source",*RETENTION)]
                branches.extend((d,c) for d in protocol["domains"] for c in conditions)
                with gzip.open(path/"ledgers"/f"{tag}.jsonl.gz","wt",encoding="utf-8") as f:
                    for domain,cond in branches:
                        for i in range(8):
                            reward = float(1+i%2)
                            test = i==0
                            fee = reward*.05*2 if test else 0.
                            rec = dict(seed=-9, method=method, domain=domain,condition=cond,job=i,
                                  public=dict(options=[dict(badge="a",fee=0.),dict(badge="b",fee=0.)],
                                              reward=reward,probe_fee=reward*.05,cue="batch"),
                                  q={"a":.7,"b":.4}, changes=[],target="a",route="a",route_fee=0.,
                                  success=True,net=reward-fee,fee=fee,probes=["a","b"] if test else [],
                                  outcomes=[False,True] if test else [],strategy="routine",horizon=5,
                                  decision_ns=100,learn_ns=20,learned_bytes=200,learning={"updated":i==7},
                                  expected_fraction=.7-fee/reward)
                            f.write(json.dumps(rec)+"\n")
            result = analyze(path)
            self.assertEqual(read_result := json.loads((path/"summary.json").read_text()),result)
            self.assertEqual(read_result["full_cost"]["baby"]["jobs"],72)
            self.assertAlmostEqual(result["full_cost"]["baby"]["expected_fraction"],.7-.1/8)
            group = next(r for r in result["groups"] if r["method"]=="baby" and r["domain"]=="parcel"
                         and r["condition"]=="stable")
            self.assertEqual((group["jobs"],group["probes"],group["two_test_jobs"],group["second_after_fail"]),
                             (8,2,1,1))
            self.assertFalse(result["decision"]["advance"])
            self.assertEqual(set(r["after_domain"] for r in result["retention"]),{"parcel","stream"})


if __name__ == "__main__":
    unittest.main()
