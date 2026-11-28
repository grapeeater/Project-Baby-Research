"""Recompute every gate from the raw result records with the auditor's own physics and scoring.
Run from Project-Baby:  py -3.12 stage11/audit/gates_from_records.py
Writes stage11/audit/out_gates.json. Does not import study.py or verify.py.
"""
import json
from collections import Counter, defaultdict

import numpy as np

from audit_common import (ARMS, AUDIT, CONDITIONS, FAMILIES, SEEDS, boot, law_b, load, make_family,
                    needed_indices, rescore)

out = {}
R = {}          # (family, condition, seed, arm) -> record with rescored rows
problems = Counter()
n_actions = n_rows = 0
for name in FAMILIES:
    for seed in SEEDS:
        family = make_family(name, seed)
        for condition in CONDITIONS:
            reference = None
            for arm in ARMS:
                data = load(name, condition, seed, arm)
                assert (data["family"], data["condition"], data["lifetime"], data["arm"]) == (
                    name, condition, seed, arm)
                expected = dict(stable=150, change=180, alternate=180)[condition]
                if len(data["episodes"]) != expected:
                    problems["episode count"] += 1
                for index, row in enumerate(data["episodes"]):
                    if row["changed"] != law_b(condition, index) or row["index"] != index:
                        problems["law schedule"] += 1
                for row in data["episodes"] + data["probes"]:
                    mine = rescore(family, row)
                    n_actions += mine["actions"]
                    n_rows += 1
                    if mine["mismatch"]:
                        problems["outcome mismatch"] += 1
                    for key in ("success", "solved", "shortest"):
                        if mine[key] != row[key]:
                            problems[key + " differs"] += 1
                    row["my"] = mine
                    row["need"] = frozenset(tuple(row["targets"][i]) for i in needed_indices(
                        family, [tuple(t) for t in row["targets"]], row["goals"]))
                for row in data["probes"]:
                    limit = row["my"]["shortest"] + 2
                    if len(row["log"]) > limit:
                        problems["probe over budget"] += 1
                for row in data["episodes"]:
                    if len(row["log"]) > 80:
                        problems["episode over 80"] += 1
                tasks = [(row["targets"], row["goals"], row["changed"]) for row in
                         data["episodes"]] + [(p["targets"], p["goals"], p["changed"], p["kind"],
                                               p["when"]) for p in data["probes"]]
                if reference is None:
                    reference = tasks
                elif tasks != reference:
                    problems["arms saw different tasks"] += 1
                R[name, condition, seed, arm] = data
out["replay"] = dict(rows=n_rows, actions=n_actions, problems=dict(problems), files=len(R))
print(out["replay"])


def probe_rates(name, condition, arm, kind, when):
    rates = []
    for seed in SEEDS:
        rows = [p for p in R[name, condition, seed, arm]["probes"]
                if p["kind"] == kind and p["when"] == when]
        assert len(rows) == 20, (name, condition, seed, arm, kind, when, len(rows))
        rates.append(np.mean([p["my"]["success"] for p in rows]))
    return rates


# ---------------- C1, C3, C6 -----------------------------------------------------------
cells = {}
for arm in ARMS:
    for name in FAMILIES:
        for kind in ("compose", "trap"):
            cells[f"{arm}/{name}/{kind}"] = boot(probe_rates(name, "stable", arm, kind, "end"))
        for when in ("before", "after"):
            cells[f"{arm}/{name}/unaffected_{when}"] = boot(
                probe_rates(name, "change", arm, "unaffected", when))
out["cells"] = cells
all_probe = [p["my"]["success"] for name in FAMILIES for seed in SEEDS
             for p in R[name, "stable", seed, "baby"]["probes"]]
pooled = float(np.mean(all_probe))
c1_cells = {f"{n}/{k}": cells[f"baby/{n}/{k}"] for n in FAMILIES for k in ("compose", "trap")}
out["C1"] = dict(pooled=pooled, n=len(all_probe), cells=c1_cells,
                 passed=bool(pooled >= 0.85 and all(v[1] >= 0.80 for v in c1_cells.values())))
out["C3"] = dict(cells={k: v for k, v in c1_cells.items() if k.startswith("sealed")},
                 passed=all(v[0] >= 0.85 and v[1] >= 0.80 for k, v in c1_cells.items()
                            if k.startswith("sealed")))
out["C2"] = dict(after={n: cells[f"baby/{n}/unaffected_after"] for n in FAMILIES},
                 before={n: cells[f"baby/{n}/unaffected_before"] for n in FAMILIES},
                 passed=all(cells[f"baby/{n}/unaffected_after"][0] >= 0.85 for n in FAMILIES))
blank = {k.split("/", 1)[1]: v[0] for k, v in cells.items() if k.startswith("blank/")}
out["C6"] = dict(blank=blank,
                 passed_compose_trap=all(v < 0.5 for k, v in blank.items()
                                         if k.endswith(("compose", "trap"))),
                 passed_including_unaffected_after=all(
                     v < 0.5 for k, v in blank.items()
                     if k.endswith(("compose", "trap", "unaffected_after"))))

# C2 detail: by depth, paired before/after
detail = {}
for name in FAMILIES:
    for when in ("before", "after"):
        by = defaultdict(list)
        for seed in SEEDS:
            for p in R[name, "change", seed, "baby"]["probes"]:
                if p["when"] == when:
                    by[len(p["need"])].append(p["my"]["success"])
        detail[f"{name}/{when}"] = {d: [len(v), float(np.mean(v))] for d, v in sorted(by.items())}
out["C2_by_depth"] = detail
# are the before and after unaffected probes the same tasks?
same = total = 0
for name in FAMILIES:
    for seed in SEEDS:
        pr = R[name, "change", seed, "baby"]["probes"]
        b = [(p["targets"], p["goals"]) for p in pr if p["when"] == "before"]
        a = [(p["targets"], p["goals"]) for p in pr if p["when"] == "after"]
        same += sum(x == y for x, y in zip(a, b))
        total += len(a)
out["C2_same_tasks_before_after"] = [same, total]
# unaffected probes whose needed set occurred in training before the probe
for name in FAMILIES:
    seen_before = n = 0
    for seed in SEEDS:
        data = R[name, "change", seed, "baby"]
        seen = {e["need"] for e in data["episodes"]}
        for p in data["probes"]:
            if p["when"] == "after":
                n += 1
                seen_before += p["need"] in seen
    out[f"C2_after_probes_with_needed_set_seen_in_training/{name}"] = [seen_before, n]

# ---------------- probe novelty, depth, trap -------------------------------------------
nov = Counter()
depths = defaultdict(Counter)
for name in FAMILIES:
    for seed in SEEDS:
        for arm in ARMS:
            data = R[name, "stable", seed, arm]
            seen = {e["need"] for e in data["episodes"]}
            train_depth = Counter(len(e["need"]) for e in data["episodes"])
            if arm == "baby":
                depths[name + "/train"].update(train_depth)
            for p in data["probes"]:
                d = len(p["need"])
                nov["probes"] += 1
                nov["not novel"] += p["need"] in seen
                nov["flag false"] += not p["novel"]
                nov["depth outside 3-5"] += not 3 <= d <= 5
                nov["distractors != 2"] += len(p["targets"]) - d != 2
                if arm == "baby":
                    depths[f"{name}/{p['kind']}"][d] += 1
                    nov["depth not 3+index%3"] += d != 3 + p["index"] % 3
                if p["kind"] == "trap":
                    need = p["need"]
                    others = [tuple(t) for t in p["targets"] if tuple(t) not in need]
                    ok = any(sum(a == b for a, b in zip(o, t)) >= 2 for o in others for t in need)
                    nov["trap without lookalike"] += not ok
out["novelty"] = dict(nov)
out["depths"] = {k: dict(sorted(v.items())) for k, v in depths.items()}

# how new are the probes at a finer grain: needed prerequisite pairs / targets seen in training
fine = {}
for name in FAMILIES:
    pair_seen = pair_total = target_seen = target_total = subset = n = 0
    for seed in SEEDS:
        family = make_family(name, seed)
        data = R[name, "stable", seed, "baby"]
        train_pairs, train_targets = set(), set()
        for e in data["episodes"]:
            need = e["need"]
            train_targets |= need
            train_pairs |= {(t, u) for t in need for u in need if t != u and family.requires(t, u)}
        for p in data["probes"]:
            need = p["need"]
            pairs = {(t, u) for t in need for u in need if t != u and family.requires(t, u)}
            pair_total += len(pairs)
            pair_seen += len(pairs & train_pairs)
            target_total += len(need)
            target_seen += len(need & train_targets)
            n += 1
            subset += pairs <= train_pairs
    fine[name] = dict(needed_pairs_seen_needed_in_training=pair_seen / pair_total,
                      needed_targets_seen_needed_in_training=target_seen / target_total,
                      probes_with_every_pair_seen=subset / n)
out["probe_fine_novelty"] = fine

# ---------------- C4 --------------------------------------------------------------------
SW = (120, 130, 140, 150, 160, 170)


def affected(family, row):
    """Does the task contain a needed target whose right choice differs between the two laws?"""
    return any(family.right(False, s, t) != family.right(True, s, t) for t in row["need"]
               for s in (0, 1))


c4 = {}
for arm in ARMS:
    for name in FAMILIES:
        wins = strict = strict_n = trivially = first_aff = first_aff_n = 0
        total = 0
        for seed in SEEDS:
            family = make_family(name, seed)
            eps = R[name, "alternate", seed, arm]["episodes"]
            for s in SW:
                total += 1
                three = eps[s:s + 3]
                won = any(e["my"]["success"] for e in three)
                wins += won
                aff = [e for e in three if affected(family, e)]
                # a win that is only on tasks the change does not touch shows no adaptation
                trivially += won and not any(e["my"]["success"] for e in aff)
                if aff:
                    strict_n += 1
                    strict += any(e["my"]["success"] for e in aff)
                # first affected episode in the 10-episode block
                block = [e for e in eps[s:s + 10] if affected(family, e)]
                if len(block) >= 2:
                    first_aff_n += 1
                    first_aff += block[1]["my"]["success"]
        c4[f"{arm}/{name}"] = dict(rate=wins / total, n=total,
                                   wins_only_on_unaffected_tasks=trivially,
                                   switches_with_affected_task_in_3=strict_n,
                                   rate_on_affected_tasks_only=strict / strict_n,
                                   second_affected_task_in_block_success=first_aff / max(1, first_aff_n))
out["C4"] = dict(cells=c4, passed=all(c4[f"baby/{n}"]["rate"] >= 0.90 for n in FAMILIES))
conf_train = sum(len(e["conflicts"]) for k, v in R.items() if k[3] == "baby" for e in v["episodes"])
conf_probe = sum(len(e["conflicts"]) for k, v in R.items() if k[3] == "baby" for e in v["probes"])
conf_stat = sum(v["stats"]["conflicts"] for k, v in R.items() if k[3] == "baby")
out["C4"]["conflicts"] = dict(logged_training=conf_train, logged_probes=conf_probe,
                              counter_in_stats=conf_stat,
                              by_family={n: sum(len(e["conflicts"]) for k, v in R.items()
                                                if k[3] == "baby" and k[0] == n
                                                for e in v["episodes"] + v["probes"])
                                         for n in FAMILIES},
                              by_condition={c: sum(len(e["conflicts"]) for k, v in R.items()
                                                   if k[3] == "baby" and k[1] == c
                                                   for e in v["episodes"] + v["probes"])
                                            for c in CONDITIONS})
# what did she do at a logged conflict: did the chosen action advance?
adv = n = 0
for k, v in R.items():
    if k[3] == "baby":
        for e in v["episodes"] + v["probes"]:
            n += len(e["conflicts"])
out["C4"]["conflicts"]["total"] = n

# ---------------- C5 --------------------------------------------------------------------
def fails(name, arm, seed):
    return sum(not e["my"]["success"] for e in R[name, "alternate", seed, arm]["episodes"][120:180])


def compare(other):
    base = np.mean([fails(n, "baby", s) for n in FAMILIES for s in SEEDS])
    oth = np.mean([fails(n, other, s) for n in FAMILIES for s in SEEDS])
    diff = [np.mean([fails(n, other, s) - fails(n, "baby", s) for n in FAMILIES]) for s in SEEDS]
    per = {n: [float(np.mean([fails(n, "baby", s) for s in SEEDS])),
               float(np.mean([fails(n, other, s) for s in SEEDS]))] for n in FAMILIES}
    return dict(baby=float(base), other=float(oth), ratio=float(oth / base), diff=boot(diff),
                per_family_baby_other=per)


reg = compare("ablated")
out["C5_registered"] = dict(reg, passed=bool(reg["diff"][1] > 0 and reg["other"] >= 1.10 * reg["baby"]))
amd = compare("conventional")
use = {}
for name in FAMILIES:
    changed = reused = total = created_blocks = index_only = 0
    for seed in SEEDS:
        eps = R[name, "alternate", seed, "baby"]["episodes"]
        for s in SW:
            total += 1
            created = sum(e["new_contexts"] for e in eps[s:s + 10])
            end_now, end_before = eps[s + 9]["context_after"], eps[s - 1]["context_after"]
            moved = created > 0 or end_now != end_before
            changed += moved
            reused += moved and created == 0
            created_blocks += created > 0
    use[name] = dict(switches=total, changed=changed / total, reused=reused / changed,
                     blocks_with_new_memory=created_blocks)
out["C5_amended"] = dict(C5a=dict(amd, passed=bool(amd["diff"][1] > 0 and amd["other"] >= 1.10 * amd["baby"])),
                         use=use, C5b=all(u["changed"] >= 0.5 for u in use.values()),
                         C5c=all(u["reused"] >= 0.9 for u in use.values()))
out["C5_amended"]["passed"] = bool(out["C5_amended"]["C5a"]["passed"] and out["C5_amended"]["C5b"]
                                   and out["C5_amended"]["C5c"])
out["alternate_failures_120_179"] = {f"{arm}/{n}": float(np.mean([fails(n, arm, s) for s in SEEDS]))
                                     for arm in ARMS for n in FAMILIES}
# number of contexts held at the end of alternate lifetimes, and total new contexts
out["contexts_alternate"] = {n: dict(Counter(R[n, "alternate", s, "baby"]["contexts"] for s in SEEDS))
                             for n in FAMILIES}
out["new_contexts_total"] = {f"{n}/{c}": sum(R[n, c, s, "baby"]["stats"]["new_contexts"] for s in SEEDS)
                             for n in FAMILIES for c in CONDITIONS}
out["revisions_total"] = {f"{n}/{c}": sum(R[n, c, s, "baby"]["stats"]["revisions"] for s in SEEDS)
                          for n in FAMILIES for c in CONDITIONS}

# ---------------- C7 pieces available from records ----------------------------------------
fr = {}
for arm in ARMS:
    for name in FAMILIES:
        fr[f"{arm}/{name}"] = dict(
            choice=sum(e["false_rules"] for c in CONDITIONS for s in SEEDS
                       for e in R[name, c, s, arm]["episodes"] + R[name, c, s, arm]["probes"]),
            prereq=sum(R[name, c, s, arm]["false_relations"] for c in CONDITIONS for s in SEEDS))
out["recorded_false_rules"] = fr
out["peak_bytes_max"] = {arm: max(v["peak_bytes"] for k, v in R.items() if k[3] == arm) for arm in ARMS}
out["slowest_decision_s"] = max(e["slowest_decision_s"] for v in R.values()
                                for e in v["episodes"] + v["probes"])
out["cpu_s_total"] = sum(v["cpu_s"] for v in R.values())

# ---------------- other descriptive numbers -----------------------------------------------
desc = {}
for arm in ARMS:
    for name in FAMILIES:
        last30 = [e["my"]["success"] for s in SEEDS for e in R[name, "stable", s, arm]["episodes"][-30:]]
        allst = [e["my"]["success"] for s in SEEDS for e in R[name, "stable", s, arm]["episodes"]]
        by_depth = defaultdict(list)
        for s in SEEDS:
            for e in R[name, "stable", s, arm]["episodes"][-30:]:
                by_depth[len(e["need"])].append(e["my"]["success"])
        desc[f"{arm}/{name}"] = dict(stable_last30=float(np.mean(last30)), stable_all=float(np.mean(allst)),
                                     last30_by_depth={d: float(np.mean(v)) for d, v in sorted(by_depth.items())})
out["training_success"] = desc
# sealed baby probe failures: how the failed actions split
split = {}
for name in FAMILIES:
    for kind in ("compose", "trap"):
        rows = [p for s in SEEDS for p in R[name, "stable", s, "baby"]["probes"] if p["kind"] == kind]
        bad = [p for p in rows if not p["my"]["success"]]
        by_depth = defaultdict(list)
        for p in rows:
            by_depth[len(p["need"])].append(p["my"]["success"])
        split[f"{name}/{kind}"] = dict(
            n=len(rows), failed=len(bad),
            failed_with_blocked_attempt=sum(p["my"]["blocked_fail"] > 0 for p in bad),
            failed_with_wrong_choice_unblocked=sum(p["my"]["choice_fail"] > 0 for p in bad),
            failed_only_wrong_choice=sum(p["my"]["blocked_fail"] == 0 for p in bad),
            stopped_before_budget=sum(len(p["log"]) < p["my"]["shortest"] + 2 for p in bad),
            success_by_depth={d: [len(v), float(np.mean(v))] for d, v in sorted(by_depth.items())})
out["probe_failure_split"] = split


def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (np.floating, np.integer, np.bool_)):
        return x.item()
    return x


(AUDIT / "out_gates.json").write_text(json.dumps(clean(out), indent=1) + "\n")
for key in ("C1", "C2", "C3", "C4", "C5_registered", "C5_amended", "C6"):
    print(key, json.dumps(clean(out[key]))[:1500])
print(json.dumps(clean({k: out[k] for k in ("novelty", "depths", "probe_fine_novelty", "C2_by_depth",
                                             "recorded_false_rules", "peak_bytes_max",
                                             "probe_failure_split", "training_success",
                                             "alternate_failures_120_179", "contexts_alternate",
                                             "new_contexts_total", "revisions_total",
                                             "C2_same_tasks_before_after")}), indent=None))
print({k: v for k, v in out.items() if k.startswith("C2_after")})
