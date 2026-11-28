"""Descriptive, evaluator-only Stage III calibration and routine diagnostics."""
from collections import Counter, defaultdict
import gzip
import json
from math import isclose
from pathlib import Path


def expected_brier(prediction, truth):
    """Expected squared error on a NEW Bernoulli(truth) observation."""
    return (prediction-truth)**2 + truth*(1-truth)


def _add(bucket, before, after, truth, direction):
    delta = after-before
    bucket.update(n=1, before=before, after=after, signed_delta=delta, absolute_delta=abs(delta),
                  brier_before=expected_brier(before,truth), brier_after=expected_brier(after,truth),
                  excess_before=(before-truth)**2, excess_after=(after-truth)**2,
                  closer=int(abs(after-truth)<abs(before-truth)-1e-12))
    if direction:
        bucket["directional_n"] += 1
        bucket["in_new_direction"] += int(delta*direction>1e-12)


def _stats(c):
    n = c["n"]
    fields = ("before","after","signed_delta","absolute_delta","brier_before","brier_after",
              "excess_before","excess_after")
    result = {"n":n, **{"mean_"+field:c[field]/n for field in fields}}
    result.update(moved_closer=c["closer"], directional_n=c["directional_n"],
                  moved_in_new_direction=c["in_new_direction"])
    return result


class Diagnostics:
    def __init__(self, lengths):
        self.lengths = lengths
        self.observed = defaultdict(Counter)
        self.initial = defaultdict(Counter)
        self.behavior = defaultdict(Counter)
        self.usage = defaultdict(Counter)
        self.blocks = defaultdict(Counter)
        self.previous = {}
        self.onset_law = {}
        self.examples = {}

    def accept(self, row, grade):
        key = tuple(row[k] for k in ("seed","domain","condition","job"))
        if key != tuple(grade[k] for k in ("seed","domain","condition","job")):
            raise ValueError(f"Trace and scoring ledger differ at {key}")
        seed, domain, cond, i = key
        if cond.startswith("retention_"):
            return
        previous = self.previous.get(key[:3])
        if (i and (previous is None or previous[0] != i-1)) or (not i and previous is not None):
            raise ValueError(f"Disordered branch at {key}")
        q = grade["q"]
        if i in grade["changes"]:
            self.onset_law[key[:3]] = (i,previous[3])
        onset = self.onset_law.get(key[:3])
        phase = ("stable" if cond == "stable" else "switch_first8" if cond=="switching" and
                 onset is not None and i-onset[0]<8 else None)
        point = dict(seed=seed,domain=domain,condition=cond,job=i)
        probes, outcomes, changes = row["probes"], row["outcomes"], row["changes"]
        expected = list(zip(probes,outcomes,strict=True))+[(row["route"],row["success"])]
        if expected != [(r["badge"],r["passed"]) for r in changes] or len(set(probes))!=len(probes):
            raise ValueError(f"Observation sequence does not match actual actions at {key}")
        if probes and row["first_reason"]["selected"]!=probes[0]:
            raise ValueError(f"Recorded first diagnostic differs from decision at {key}")
        if len(probes)==2 and row["second_reason"]["selected"]!=probes[1]:
            raise ValueError(f"Recorded second diagnostic differs from decision at {key}")
        if not isclose(row["fee"],len(probes)*row["public"]["probe_fee"],abs_tol=1e-10):
            raise ValueError(f"Observed fee differs at {key}")
        if phase is not None:
            for badge,estimate in row["first_reason"]["beliefs"].items():
                role = "target" if badge==grade["target"] else "other"
                bucket = self.initial[phase,role]
                bucket.update(n=1,brier=expected_brier(estimate,q[badge]),excess=(estimate-q[badge])**2)
            for k, change in enumerate(changes):
                badge = change["badge"]
                role = "target" if badge==grade["target"] else "other"
                direction = q[badge]-onset[1][badge] if phase=="switch_first8" else 0.
                passed = "pass" if change["passed"] else "fail"
                kind = "diagnostic" if k<len(probes) else "production"
                for source,scope in (("all","all"),("all",role),(kind,role)):
                    _add(self.observed[phase,scope,passed,source],
                         change["before"],change["after"],q[badge],direction)
                if not change["passed"] and role=="target":
                    self.examples.setdefault(phase+"_target_failure",point | dict(
                        observation=kind,badge=badge,before=change["before"],after=change["after"],
                        private_actual_q=q[badge],private_prior_q=onset[1][badge] if phase=="switch_first8" else q[badge]))

        routine, horizon = row["strategy"], row["horizon"]
        b = self.behavior[domain,cond]
        b.update(jobs=1,probes=len(probes),two_test_sequences=int(len(probes)==2),
                 second_after_pass=int(len(probes)==2 and outcomes[0]),
                 second_after_fail=int(len(probes)==2 and not outcomes[0]))
        if previous is not None:
            b.update(routine_switches=int(routine!=previous[1]),horizon_switches=int(horizon!=previous[2]))
        length = self.lengths["source" if cond=="source" else "heldout"]
        bands = ["all"]
        if i<32:
            bands.append("first32")
        if i>=length-32:
            bands.append("last32")
        for band in bands:
            self.usage[domain,cond,band][horizon] += 1
        learn = row["learning"]
        if learn["updated"]:
            before, after, observed = (learn[k] for k in ("prediction_before","prediction_after","block_return"))
            c = self.blocks[domain,cond]
            c.update(updates=1, absolute_change=abs(after-before), signed_change=after-before,
                     toward_selected_return=int(abs(after-observed)<abs(before-observed)-1e-12))
            self.examples.setdefault("first_"+("source" if cond=="source" else "heldout")+"_strategy_update",
                                point | dict(strategy=routine,prediction_before=before,prediction_after=after,
                                            observed_eight_job_net_fraction=observed,
                                            blocks_for_strategy=learn["blocks_for_strategy"]))
        if probes:
            which = "source" if cond=="source" else "heldout"
            self.examples.setdefault("first_"+which+"_paid_test",point | dict(
                strategy=routine,horizon=horizon,probe=probes[0],passed=outcomes[0],fee_each=row["public"]["probe_fee"],
                total_fee=row["fee"],prior=changes[0]["before"],posterior=changes[0]["after"],
                route=row["route"],success=row["success"],net=row["net"]))
        self.previous[key[:3]] = i,routine,horizon,q

    def result(self):
        return dict(noise_and_drift=[dict(phase=p,role=r,observation=y,source=k,**_stats(v))
                for (p,r,y,k),v in sorted(self.observed.items())],
            initial_forecasts=[dict(phase=p,role=r,n=c["n"],mean_expected_brier=c["brier"]/c["n"],
                    mean_squared_reliability_error=c["excess"]/c["n"]) for (p,r),c in sorted(self.initial.items())],
            actual_routines=[dict(domain=d,condition=k,**dict(c)) for (d,k),c in sorted(self.behavior.items())],
            horizon_use=[dict(domain=d,condition=k,window=w,counts=dict(c))
                         for (d,k,w),c in sorted(self.usage.items())],
            strategy_fit=[dict(domain=d,condition=k,updates=c["updates"],
                    toward_observed_block_return=c["toward_selected_return"],
                    mean_absolute_selected_prediction_change=c["absolute_change"]/c["updates"])
                    for (d,k),c in sorted(self.blocks.items())],examples=self.examples,
            interpretation="Observation-conditioned statistics weight actual paid tests and production feedback. "
                "Brier is expected error on a fresh Bernoulli draw at the evaluator probability. Excess Brier "
                "removes irreducible q(1-q). An individual failure can be noise under both laws. "
                "Revision toward the new law does not prove explicit change detection. Observed block returns "
                "fit the chosen routine only. They supply no causal labels for unexecuted alternatives.")


def run(out):
    out = Path(out)
    manifest = json.loads((out/"manifest.json").read_text(encoding="utf-8"))
    p = manifest["protocol"]
    diagnostic = Diagnostics({"source":p["source_jobs"],"heldout":p["jobs"]})
    for seed in manifest["seeds"]:
        name = f"{seed}-baby.jsonl.gz"
        with gzip.open(out/"traces"/name,"rt",encoding="utf-8") as observed, gzip.open(
                out/"ledgers"/name,"rt",encoding="utf-8") as scored:
            for event,truth in zip(observed,scored,strict=True):
                diagnostic.accept(json.loads(event),json.loads(truth))
    report = diagnostic.result()
    destination = out/"diagnostics.json"
    temporary = destination.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding="utf-8")
    temporary.replace(destination)
    return report
