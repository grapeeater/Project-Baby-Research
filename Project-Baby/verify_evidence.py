"""Post-run verifier. Example: python verify_evidence.py results/official

Reads complete recordings only. No saved checkpoint is deserialized.
"""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import product
import json
import math
import os
from pathlib import Path
import random
import sys

from common import Board, Node, State
from reference import solve
from worlds import Rules


ROOT = Path(__file__).resolve().parent
STATE = ("node", "remaining", "mark", "used")
WORK = ("expansions", "hits", "cross_caller_hits", "dependency_checks", "evictions", "invalidations")
DISCOVERY = ("discover", "adapt")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def same(actual, expected, label):
    if isinstance(expected, float) and isinstance(actual, (float, int)):
        equal = math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-11)
    else:
        equal = actual == expected
    if not equal:
        raise ValueError(f"{label}: {actual} != {expected}")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def cases_key(record):
    return (record["stage"], record["episode"])


def rows(file):
    for number, line in enumerate(file, 1):
        try:
            yield number, json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{file.name}:{number}: invalid JSON") from exc


def expected_state(public, route, action, emission):
    node, ticks, mark, used = (public[k] for k in STATE)
    here = route[node]
    actions = ([] if used else ["read"]) + [f"go{i}" for i in range(len(here["edges"]))]
    if here["terminal"]:
        actions += ["out0", "out1"]
    actions += ["abstain"]
    same(public["legal"], actions, "legal action display")
    check(action in actions and ticks > 0, "unavailable action in trace")
    same((here["badge"], here["price"]), (public["badge"], public["read_fee"]), "map fields")
    if action == "read":
        check(emission in ("0", "1", "-"), "unknown sensor report")
        used = True
        if emission != "-":
            mark = emission
    else:
        check(emission is None, "unpaid report")
        if action.startswith("go"):
            node, used = here["edges"][int(action[2:])], False
    return dict(node=node, remaining=ticks-1, mark=mark, used=used)


def check_episode(ledger, events, totals, world, cases):
    last = events[-1]
    same(ledger["actions"], len(events), "episode action count")
    costs = sum(e["outcome"]["fee"] for e in events)
    same(costs, ledger["probe_fee"], "episode fee")
    same(ledger["decision_ns"], [e["decision_ns"] for e in events], "decision timing ledger")
    same(ledger["success"], last["success"], "committed episode score")
    same(ledger["claimed"], events[0]["reason"]["feasible"], "initial feasibility claim")
    for field in ("domain", "stage", "episode", "goal", "scenario", "method"):
        same(ledger[field], last[field], f"episode {field}")
    for field in WORK:
        same(ledger[field], sum(e["reason"][field] for e in events), field)

    success = last["success"]
    feasible = ledger["oracle_feasible"]
    counts = Counter(episodes=1, decision_count=len(events), probe_cost=costs,
                     successes=int(success is True), failures=int(success is False),
                     abstentions=int(success is None), feasible_episodes=int(feasible),
                     feasible_successes=int(feasible and success is True),
                     feasible_noncompletions=int(feasible and success is not True),
                     impossible_abstentions=int(not feasible and success is None),
                     claimed_feasible=int(ledger["claimed"]),
                     failed_claims=int(ledger["claimed"] and success is not True),
                     decision_ns=sum(ledger["decision_ns"]))
    if feasible and success is True:
        counts["successful_fee_above_oracle"] += int(costs > ledger["oracle_fee"])
        counts["successful_fee_below_oracle"] += int(costs < ledger["oracle_fee"])
    totals[ledger["method"], ledger["stage"]].update(counts)
    world[ledger["seed"], ledger["method"], ledger["stage"]].update(counts)
    case = ledger["scenario"], ledger["goal"], ledger["variant"], ledger["cycle"]
    check(case not in cases, "duplicate assessment case in one stage")
    cases.add(case)


def audit_worker(data, seed, method, part, protocol, totals, worlds):
    tag = f"{seed}-{method}-{part}"
    res = read(data / "resources" / f"{tag}.json")
    same((res["seed"], res["method"], res["part"]), (seed, method, part), "worker metadata")
    checkpoint = data / "checkpoints" / f"{tag}.pkl"
    same(checkpoint.stat().st_size, res["checkpoint_bytes"], "checkpoint size")
    check(res["checkpoint_bytes"] > 0 and (data / "logs" / f"{tag}.log").is_file(), "missing checkpoint/log")
    check(res["peak_learned_bytes"] <= protocol["learning_bytes"], "learned resource ceiling")
    check(res["rss_peak"] <= protocol["rss_bytes"] and res["elapsed_s"] <= protocol["worker_seconds"],
          "recorded worker ceiling")
    records = {}
    with (data / "episodes" / f"{tag}.jsonl").open(encoding="utf-8") as file:
        for number, record in rows(file):
            key = cases_key(record)
            check(key not in records, f"{tag} episode ledger line {number} duplicates a key")
            same((record["seed"], record["method"]), (seed, method), "ledger identity")
            records[key] = record
    sensor_law = Rules(seed)
    changed_law = sensor_law.shifted()
    oracle = {}
    digest = hashlib.sha256()
    count = Counter()
    tags = defaultdict(set)
    timeline = []
    discovered = set()
    prior_after, active_key, board_json, ledger, history_law = (None,) * 5
    compressed = data / "traces" / f"{tag}.jsonl.gz"
    with gzip.open(compressed, "rt", encoding="utf-8") as file:
        for number, event in rows(file):
            try:
                stage, episode = key = cases_key(event)
                obs, result = event["observation"], event["outcome"]
                action, symbol = event["action"], result["emission"]
                same(event["method"], method, "trace identity")
                count["events"] += 1
                if not timeline:
                    active_key = key
                    ledger = None if stage in DISCOVERY else records.pop(key)
                    history_law = changed_law if stage in ("adapt", "drift_before", "drift_after") else sensor_law
                    route = obs["route"]
                    board_json = {"nodes": route, "horizon": obs["remaining"]}
                    same(tuple(obs[k] for k in STATE), (0, board_json["horizon"], "?", False), "initial state")
                    if ledger is not None:
                        board = Board(tuple(Node(n["badge"], n["price"], tuple(n["edges"]), n["terminal"])
                                            for n in route), board_json["horizon"])
                        goal = event["goal"]
                        cache_key = stage.startswith("drift"), board, goal
                        if cache_key not in oracle:
                            feasible, best, _ = solve(history_law, board, goal, State(remaining=board.horizon))
                            oracle[cache_key] = feasible, best if feasible else None
                        same((ledger["oracle_feasible"], ledger["oracle_fee"]), oracle[cache_key], "oracle labels")
                else:
                    same(key, active_key, "unfinished episode")
                    same({k: obs[k] for k in STATE}, prior_after, "public state continuity")
                    check("route" not in obs, "unexpected second initial observation")
                    for field in ("scenario", "goal", "domain"):
                        same(event[field], timeline[0][field], f"changed {field} during episode")
                after = expected_state(obs, board_json["nodes"], action, symbol)
                same(after, result["next_state"], "observed next state")
                same(result["fee"], obs["read_fee"] if action == "read" else 0, "billed action")
                ended = after["remaining"] == 0 or action in ("out0", "out1", "abstain")
                same(result["ended"], ended, "termination")
                success = event["success"]
                outcome = ("continue" if not ended else "abstained" if action == "abstain"
                           else "success" if success is True else "failed")
                same(result["result"], outcome, "recorded outcome")
                if not ended or action == "abstain":
                    check(success is None, "spurious terminal score")
                elif action not in ("out0", "out1"):
                    check(success is False, "timeout score")
                else:
                    check(isinstance(success, bool), "commitment without score")
                if action == "read":
                    same(symbol == "-", obs["badge"] not in history_law.live_readers, "real sensor support")
                count["paid_reads"] += action == "read"
                if event["learned_bytes"] is not None:
                    check(0 < event["learned_bytes"] <= protocol["learning_bytes"], "trace memory cap")
                if ledger is None:
                    expected_phase = "discover" if part == "source" else "adapt"
                    same(stage, expected_phase, "discovery phase")
                    public_trace = [episode, board_json, event["goal"], {k:obs[k] for k in STATE},
                                    action, symbol, after, ended, success]
                    digest.update(json.dumps(public_trace, sort_keys=True, separators=(",", ":")).encode())
                    digest.update(b"\n")
                    count["discovery_actions"] += 1
                    count["discovery_probe_fee"] += result["fee"]
                    if ended:
                        check(episode not in discovered, "duplicate discovery episode")
                        discovered.add(episode)
                        count["discovery_resets"] += 1
                        count["discovery_successes"] += int(success is True)
                        count["discovery_failures"] += int(success is False)
                        count["discovery_abstentions"] += int(success is None)
                else:
                    check(0 < event["decision_ns"] <= protocol["decision_ms"] * 1e6, "decision time cap")
                    bit = ledger["variant"]
                    if action == "read" and symbol != "-":
                        same(symbol, str(bit), "frozen reading vs hidden scorer record")
                    if action in ("out0", "out1"):
                        same(success, history_law.accepts(event["goal"], bit, action), "terminal scorer")
                    count["eval_decision_ns"] += event["decision_ns"]
                timeline.append(event)
                prior_after = after
                if ended:
                    if ledger is not None:
                        check_episode(ledger, timeline, totals, worlds, tags[stage])
                        count["scored_episodes"] += 1
                    timeline = []
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise ValueError(f"{tag} action trace line {number}: {exc}") from exc
    check(not timeline and not records, f"{tag}: truncated trace or unmatched ledger episodes")
    for field in ("discovery_actions", "discovery_probe_fee", "discovery_resets", "discovery_successes",
                  "discovery_failures", "discovery_abstentions", "eval_decision_ns"):
        same(count[field], res[field], f"{tag} {field}")
    same(digest.hexdigest(), res["discovery_digest"], f"{tag} shared-experience digest recomputation")
    k = protocol["classroom_episodes"] if part=="source" else protocol["drift_episodes"]
    same(discovered, set(range(k)), f"{tag} expected discovery episode IDs")
    expected_stages = ({"cold", "parcel", *(f"lesson{i}" for i in protocol["lessons"])} if part == "source"
                       else {"parser", "drift_before", "drift_after"})
    same(set(tags), expected_stages, f"{tag} assessed stages")
    for stage, cases in tags.items():
        scenarios = {c[0] for c in cases}
        same(len(scenarios), 6, f"{tag} number of templates")
        cycles = protocol["cycles"] if stage in ("parcel", "parser") else 1
        same(cases, set(product(scenarios, ("A", "B", "C"), (0, 1), range(cycles))), f"{tag} case coverage")
    return count, digest.hexdigest(), tags, res, sha256(checkpoint)


def paired_check(pairs, draws):
    # The frozen statistic uses per-world means and resamples complete matched worlds.
    generator = random.Random(73021)
    samples = []
    for _ in range(draws):
        selected = [pairs[generator.randrange(len(pairs))] for _ in pairs]
        samples.append(sum(x for x,_ in selected) / sum(y for _,y in selected) - 1)
    samples.sort()
    def at(p):
        x = p * (len(samples)-1)
        i = int(x)
        return samples[i] + (x-i) * (samples[math.ceil(x)]-samples[i])
    return sum(x for x,_ in pairs)/sum(y for _,y in pairs)-1, (at(.025), at(.975))


def verify(data):
    same(read(data / "status.json")["state"], "complete", "study status")
    manifest, summary = read(data / "manifest.json"), read(data / "summary.json")
    protocol, seeds = manifest["protocol"], manifest["seeds"]
    methods = protocol["methods"]
    source_hashes = {name: sha256(ROOT / name) for name in manifest["files"]}
    same(source_hashes, manifest["files"], "registered source hashes on disk")
    same(read(ROOT / "protocol.json"), protocol, "protocol content")
    same(seeds, [protocol["development_seed"]] if manifest["development"] else protocol["official_seeds"],
         "registered seed set")
    qualification = read(data / "qualification.json")
    same(summary["qualification"], qualification, "qualified histories and source gate record")
    for split in ("train", "parcel", "parser", "drift"):
        q = qualification[split]
        same(q["seeds"], seeds, f"{split} verified seeds")
        check(q["histories"] > 0 and q["decisions"] == 3*q["histories"], "qualification accounting")
        for field in ("decisions", "histories", "concrete_transitions"):
            same(q[field], sum(x[field] for x in q["per_seed"]), f"{split} {field}")
    streams, digests, matched_cases = Counter(), {}, {}
    totals, by_world = defaultdict(Counter), defaultdict(Counter)
    checkpoints, controllers = {}, Counter()
    expected = set()
    for seed, method, part in product(seeds, methods, ("source", "transfer")):
        tag = f"{seed}-{method}-{part}"
        expected.add(tag)
        count, digest, cases, resources, stamp = audit_worker(
            data, seed, method, part, protocol, totals, by_world)
        tuple_key = seed, part
        same(cases, matched_cases.setdefault(tuple_key, cases), f"{tag} matched all evaluation cases")
        same(digest, digests.setdefault(tuple_key, digest), f"{tag} common exploration")
        streams.update(count)
        controllers[method] += count["eval_decision_ns"] + resources["fit_ns"] + resources["learning_ns"]
        checkpoints[tag] = stamp
    for folder, suffix in (("checkpoints",".pkl"), ("episodes",".jsonl"), ("resources",".json"),
                           ("traces",".jsonl.gz"), ("logs",".log")):
        names = {f.name.removesuffix(suffix) for f in (data/folder).glob(f"*{suffix}")}
        same(names, expected, f"worker file inventory under {folder}")
    group_map = {(r["method"],r["stage"]):r for r in summary["groups"]}
    same(set(group_map), set(totals), "summary groups")
    for key, bucket in totals.items():
        for field in ("episodes", "decision_count", "probe_cost", "successes", "abstentions",
                      "feasible_episodes", "feasible_successes", "impossible_abstentions",
                      "claimed_feasible", "failed_claims", "decision_ns"):
            same(group_map[key][field], bucket[field], f"summary {key} {field}")
    source_gate = []
    for seed in seeds:
        cold, late, parcel = [by_world[seed, "baby", s] for s in ("cold",f"lesson{protocol['lessons'][-1]}","parcel")]
        delta = late["feasible_successes"]/late["feasible_episodes"] - cold["feasible_successes"]/cold["feasible_episodes"]
        chance = parcel["feasible_successes"]/parcel["feasible_episodes"]
        abstain = parcel["impossible_abstentions"]/(parcel["episodes"] - parcel["feasible_episodes"])
        failed = parcel["failed_claims"]/parcel["claimed_feasible"]
        passed = delta >= .20 and chance >= .90 and abstain >= .95 and failed <= .01
        source_gate.append(dict(seed=seed, source_gain=delta, parcel_feasible_rate=chance,
                                impossible_abstention_rate=abstain, failed_claim_rate=failed, passed=passed))
    same(source_gate, qualification["parcel_learning_gate"], "independent source qualification")
    same(dict(controllers), summary["controller_gate"]["total_controller_ns"], "controller work costs")
    comparisons = {}
    for row in summary["comparisons"]:
        stage = row["domain"]
        pairs = []
        for seed in seeds:
            a, b = (by_world[seed, m, stage] for m in ("baby","cache"))
            pairs.append((a["decision_ns"]/a["decision_count"], b["decision_ns"]/b["decision_count"]))
        estimate, interval = paired_check(pairs, protocol["family_bootstrap_draws"])
        same(estimate, row["relative_decision_time"], f"{stage} time effect")
        for x,y in zip(interval, row["interval95"], strict=True):
            same(x, y, f"{stage} confidence interval")
        a, b = (totals[m, stage] for m in ("baby","cache"))
        change = a["successes"]/a["episodes"] - b["successes"]/b["episodes"]
        fee_ok = a["probe_cost"]/a["episodes"] <= 1.01*b["probe_cost"]/b["episodes"]
        passed = interval[1] <= -.10 and change >= -.01 and fee_ok
        same(row["meets_domain_gate"], passed, f"{stage} gate")
        comparisons[stage] = dict(relative_decision_time=estimate, interval95=interval, passed=passed)
    same(set(comparisons), {"parcel", "parser"}, "comparison domains")
    passed = all(r["passed"] for r in comparisons.values()) and controllers["baby"] <= controllers["cache"]
    same(passed, summary["comparative_gate_passed"], "registered advancement call")
    return dict(audit="passed", scope="Completed local evidence. Checkpoint bytes hashed without loading objects.",
                manifest_source_commit=manifest["source_commit"], frozen_source_hashes=source_hashes,
                summary_sha256=sha256(data/"summary.json"), checkpoint_sha256=checkpoints,
                verified_workers=len(expected), verified_discovery_digests={
                    f"{s}-{p}":v for (s,p),v in digests.items()}, trace_reconciliation=dict(streams),
                comparisons=comparisons, source_gate=source_gate, controller_ns=controllers,
                comparative_gate_passed=passed, frozen_observations=[
                    dict(method=m, stage=s, **v) for (m,s),v in sorted(totals.items())],
                fee_interpretation="Per successful feasible rollout versus the oracle's minimum expected fee. "
                                   "Cost differences on noncompletions do not represent successful policies.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--report", type=Path, help="default: evidence_audit.json inside the completed run")
    args = parser.parse_args()
    if not (args.directory / "status.json").is_file() or read(args.directory/"status.json")["state"] != "complete":
        parser.error("audit requires an already completed run")
    report = args.report or args.directory / "evidence_audit.json"
    try:
        result = verify(args.directory)
    except Exception as exc:
        result = {"audit":"failed", "error":f"{type(exc).__name__}: {exc}"}
    temporary = report.with_suffix(report.suffix+".tmp")
    temporary.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    os.replace(temporary, report)
    print(result.get("error",f"Verified completed study. Audit report: {report}"))
    return 0 if result["audit"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
