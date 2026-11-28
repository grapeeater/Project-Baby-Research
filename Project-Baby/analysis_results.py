"""Summarize a frozen experiment from its raw episode and resource ledgers."""

import json
import math
import random
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path


COUNTERS = ("expansions", "hits", "cross_caller_hits", "dependency_checks", "evictions", "invalidations")
RESOURCE_TOTALS = ("fit_ns", "learning_ns", "exploration_ns", "discovery_actions",
                   "discovery_probe_fee", "discovery_failures", "discovery_resets",
                   "elapsed_s", "cpu_s", "checkpoint_bytes", "memory_audit_ns")
RESOURCE_PEAKS = ("rss_peak", "workspace_peak", "peak_learned_bytes")
BOOTSTRAP_SEED = 73021


def ratio(a, b):
    return a / b if b else None


def percentile(sorted_data, probability):
    if not sorted_data:
        return None
    pos = probability * (len(sorted_data) - 1)
    lo = math.floor(pos)
    return sorted_data[lo] + (pos - lo) * (sorted_data[math.ceil(pos)] - sorted_data[lo])


@dataclass
class Stats:
    episodes: int = 0
    successes: int = 0
    feasible: int = 0
    feasible_wins: int = 0
    abstentions: int = 0
    impossible_abstentions: int = 0
    claims: int = 0
    failed_claims: int = 0
    impossible_claims: int = 0
    actions: int = 0
    fees: int = 0
    oracle_fee: float = 0.
    oracle_fee_count: int = 0
    decisions: int = 0
    decision_ns: int = 0
    learned_peak: int = 0
    counters: dict = field(default_factory=lambda: dict.fromkeys(COUNTERS, 0))
    latency: list = field(default_factory=list)

    def add(self, event, latency=False):
        win = event["success"] is True
        abstained = event["success"] is None
        feasible = event["oracle_feasible"]
        claimed = event["claimed"]
        self.episodes += 1
        self.successes += win
        self.abstentions += abstained
        self.feasible += feasible
        self.feasible_wins += feasible and win
        self.impossible_abstentions += not feasible and abstained
        self.claims += claimed
        self.failed_claims += claimed and not win
        self.impossible_claims += claimed and not feasible
        self.actions += event["actions"]
        self.fees += event["probe_fee"]
        if event["oracle_fee"] is not None:
            self.oracle_fee += event["oracle_fee"]
            self.oracle_fee_count += 1
        times = event["decision_ns"]
        self.decisions += len(times)
        self.decision_ns += sum(times)
        self.learned_peak = max(self.learned_peak, event["peak_learned_bytes"] or 0)
        for name in COUNTERS:
            self.counters[name] += event.get(name, 0)
        if latency:
            self.latency.extend(times)

    def values(self):
        data = {
            "episodes": self.episodes, "successes": self.successes,
            "success_rate": ratio(self.successes, self.episodes),
            "feasible_episodes": self.feasible, "feasible_successes": self.feasible_wins,
            "feasible_success_rate": ratio(self.feasible_wins, self.feasible),
            "abstentions": self.abstentions, "abstain_rate": ratio(self.abstentions, self.episodes),
            "impossible_episodes": self.episodes - self.feasible,
            "impossible_abstentions": self.impossible_abstentions,
            "impossible_abstain_rate": ratio(self.impossible_abstentions, self.episodes - self.feasible),
            "claimed_feasible": self.claims, "failed_claims": self.failed_claims,
            "failed_claim_rate": ratio(self.failed_claims, self.claims),
            "impossible_claims": self.impossible_claims, "external_actions": self.actions,
            "probe_cost": self.fees, "probe_cost_mean": ratio(self.fees, self.episodes),
            "oracle_fee_mean_feasible": ratio(self.oracle_fee, self.oracle_fee_count),
            "decision_count": self.decisions, "decision_ns": self.decision_ns,
            "mean_ns_per_decision": ratio(self.decision_ns, self.decisions),
            "peak_learned_bytes": self.learned_peak, **self.counters,
        }
        if self.latency:
            self.latency.sort()
            for q, label in [(.5, "p50"), (.95, "p95")]:
                data[f"decision_{label}_ms"] = percentile(self.latency, q) / 1e6
        return data


def paired_interval(pairs, draws):
    """Ratio of sums of per-world decision means. Resample matched worlds."""
    if not pairs or draws < 1 or any(b <= 0 for _, b in pairs):
        return None, None
    rng = random.Random(BOOTSTRAP_SEED)
    n = len(pairs)
    estimates = []
    for _ in range(draws):
        baby = cache = 0.
        for _ in range(n):
            x, y = pairs[rng.randrange(n)]
            baby += x
            cache += y
        estimates.append(baby / cache - 1.)
    estimates.sort()
    estimate = sum(a for a, _ in pairs) / sum(b for _, b in pairs) - 1.
    return estimate, [percentile(estimates, .025), percentile(estimates, .975)]


def world_upper_bound(k, n):
    """Exact one-sided 95% binomial upper limit on *world* violation rate."""
    if not n:
        return None
    if k == n:
        return 1.
    lo, hi = 0., 1.
    for _ in range(52):
        p = (lo + hi) / 2
        cdf = sum(math.comb(n, j) * p**j * (1-p)**(n-j) for j in range(k+1))
        if cdf > .05:
            lo = p
        else:
            hi = p
    return (lo + hi) / 2


def slices(bins, labels):
    return [dict(zip(labels, key)) | bucket.values() for key, bucket in sorted(bins.items())]


def parse_ledger(file):
    with file.open(encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            if line.strip():
                try:
                    yield json.loads(line)
                except ValueError as exc:
                    raise ValueError(f"{file}:{number} contains invalid JSON") from exc


def summarize(path: Path, protocol: dict, qualification: dict) -> dict:
    path = Path(path)
    groups, worlds, scenarios, cycles = (defaultdict(Stats) for _ in range(4))
    case_sets = defaultdict(set)
    for f in sorted((path / "episodes").glob("*.jsonl")):
        for event in parse_ledger(f):
            method, stage, domain = (event[k] for k in ("method", "stage", "domain"))
            group = (method, stage, domain)
            groups[group].add(event, latency=True)
            worlds[(*group, event["seed"])].add(event)
            scenarios[(*group, event["scenario"])].add(event)
            if stage in ("parcel", "parser"):
                cycles[(*group, event["cycle"])].add(event, latency=True)
                case_sets[(*group, event["seed"])].add((event["scenario"], event["goal"],
                                                        event["variant"], event["cycle"]))

    workers = [json.loads(f.read_text(encoding="utf-8-sig"))
               for f in sorted((path / "resources").glob("*.json"))]
    method_resources = {}
    for method in protocol["methods"]:
        runs = [w for w in workers if w["method"] == method]
        row = {k: sum(w.get(k, 0) or 0 for w in runs) for k in RESOURCE_TOTALS}
        row.update({k: max((w.get(k, 0) or 0 for w in runs), default=0) for k in RESOURCE_PEAKS})
        row["workers"] = len(runs)
        row["evaluation_decision_ns"] = sum(v.decision_ns for (m, _, _), v in groups.items() if m == method)
        row["total_controller_ns"] = row["evaluation_decision_ns"] + row["fit_ns"] + row["learning_ns"]
        method_resources[method] = row
    digest_sets = defaultdict(dict)
    for w in workers:
        digest_sets[w["seed"], w["part"]][w["method"]] = w.get("discovery_digest")
    shared = [{"seed": seed, "part": part, "methods": len(digests), "all_identical":
               set(digests) == set(protocol["methods"]) and None not in digests.values()
               and len(set(digests.values())) == 1} for (seed, part), digests in sorted(digest_sets.items())]

    seeds = protocol["official_seeds"]
    comparisons = []
    for domain in ("parcel", "parser"):
        by_seed = []
        pairs = []
        for seed in seeds:
            a = worlds.get(("baby", domain, domain, seed))
            b = worlds.get(("cache", domain, domain, seed))
            if a and b and a.decisions and b.decisions and b.decision_ns:
                x, y = a.decision_ns / a.decisions, b.decision_ns / b.decisions
                a_cases = case_sets["baby", domain, domain, seed]
                b_cases = case_sets["cache", domain, domain, seed]
                paired_cases = a_cases == b_cases and len(a_cases) == a.episodes == b.episodes
                by_seed.append({"seed": seed, "baby_mean_ns": x, "cache_mean_ns": y,
                                "same_cases_once_per_arm": paired_cases, "relative_difference": x/y - 1.})
                pairs.append((x, y))
        diff, interval = paired_interval(pairs, protocol["family_bootstrap_draws"])
        both = groups.get(("baby", domain, domain)), groups.get(("cache", domain, domain))
        success_diff = fee_diff = fee_ratio = None
        fees_ok = success_ok = False
        if all(both):
            a, b = both
            success_diff = a.successes/a.episodes - b.successes/b.episodes
            fee_a, fee_b = a.fees/a.episodes, b.fees/b.episodes
            fee_diff = fee_a - fee_b
            fee_ratio = ratio(fee_a, fee_b)
            fees_ok = fee_a <= fee_b * 1.01
            success_ok = success_diff >= -.01
        complete = len(pairs) == len(seeds) and bool(pairs)
        paired_cases = complete and all(x["same_cases_once_per_arm"] for x in by_seed)
        comparisons.append({"domain": domain, "paired_worlds": len(pairs), "all_worlds_present": complete,
                            "all_cases_paired": paired_cases,
                            "relative_decision_time": diff, "interval95": interval,
                            "per_seed": by_seed, "success_difference": success_diff,
                            "probe_fee_difference": fee_diff, "probe_fee_ratio": fee_ratio,
                            "success_noninferior": success_ok, "probe_noninferior": fees_ok,
                            "meets_domain_gate": bool(paired_cases and interval and interval[1] <= -.10
                                                      and fees_ok and success_ok)})

    by_world = slices(worlds, ("method", "stage", "domain", "seed"))
    coverage = []
    for (method, stage, domain), bucket in sorted(groups.items()):
        if stage not in ("parcel", "parser"):
            continue
        applicable = [r for r in by_world if (r["method"], r["stage"], r["domain"]) == (method, stage, domain)
                      and r["impossible_episodes"]]
        bad = sum(bool(r["impossible_claims"]) for r in applicable)
        coverage.append({"method": method, "stage": stage, "worlds_with_impossible_cases": len(applicable),
                         "worlds_claiming_any_impossible_start": bad,
                         "world_violation_upper95": world_upper_bound(bad, len(applicable)),
                         "impossible_claims": bucket.impossible_claims,
                         "impossible_episodes": bucket.episodes - bucket.feasible})
    drift = []
    scenario_costs = []
    for (method, stage, domain, scenario), after in sorted(scenarios.items()):
        if method == "baby" and stage in ("parcel", "parser"):
            conventional = scenarios.get(("cache", stage, domain, scenario))
            if conventional and after.decisions and conventional.decision_ns:
                scenario_costs.append({"domain": domain, "scenario": scenario, "baby_n": after.episodes,
                    "cache_n": conventional.episodes,
                    "relative_decision_time": ((after.decision_ns / after.decisions) /
                                               (conventional.decision_ns / conventional.decisions)) - 1.,
                    "success_difference": after.successes/after.episodes - conventional.successes/conventional.episodes,
                    "mean_fee_difference": after.fees/after.episodes - conventional.fees/conventional.episodes})
        if stage != "drift_after":
            continue
        before = scenarios.get((method, "drift_before", domain, scenario))
        if before:
            drift.append({"method": method, "scenario": scenario, "before_n": before.episodes,
                          "after_n": after.episodes, "before_success": ratio(before.successes, before.episodes),
                          "after_success": ratio(after.successes, after.episodes),
                          "before_mean_fee": ratio(before.fees, before.episodes),
                          "after_mean_fee": ratio(after.fees, after.episodes)})
    totals = {m: v["total_controller_ns"] for m, v in method_resources.items()}
    required_workers = {(s, m, p) for s in seeds for m in protocol["methods"] for p in ("source", "transfer")}
    present_workers = {(w["seed"], w["method"], w["part"]) for w in workers}
    resources_complete = required_workers == present_workers and len(workers) == len(required_workers)
    controller_ok = (resources_complete and totals.get("cache", 0) > 0 and
                     0 < totals.get("baby", 0) <= totals["cache"])
    passed = all(row["meets_domain_gate"] for row in comparisons) and controller_ok
    return {
        "protocol": protocol["id"], "qualification": qualification,
        "groups": slices(groups, ("method", "stage", "domain")),
        "comparisons": comparisons,
        "controller_gate": {"all_workers_present": resources_complete, "total_controller_ns": totals,
                            "no_regression": controller_ok},
        "comparative_gate_passed": passed,
        "resources": {"by_method": method_resources, "discovery_equality_by_world": shared},
        "per_world": by_world, "per_scenario": slices(scenarios, ("method", "stage", "domain", "scenario")),
        "reuse_cycles": slices(cycles, ("method", "stage", "domain", "cycle")),
        "drift_by_scenario": drift, "impossible_coverage": coverage,
        "scenario_comparisons": sorted(scenario_costs, key=lambda r: -r["relative_decision_time"]),
        "inference": {"bootstrap_seed": BOOTSTRAP_SEED, "bootstrap_draws": protocol["family_bootstrap_draws"],
                      "unit": "Paired independently seeded worlds. Episodes and repeated cycles are nested.",
                      "cost_gate": "Ratio of summed within-world mean decision times minus one; percentile interval.",
                      "controller": "All evaluation decision times plus worker learning and fit time. Acquisition wall time is separately metered.",
                      "null_success": "Abstention. All episode starts enter overall success."},
    }
