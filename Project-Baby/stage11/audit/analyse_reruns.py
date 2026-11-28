"""Summarise out_rerun_*.json.  py -3.12 stage11/audit/analyse_reruns.py"""
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

AUDIT = Path(__file__).resolve().parent
SW = (120, 130, 140, 150, 160, 170)
out = {}

rows = json.loads((AUDIT / "out_rerun_frozen.json").read_text())
out["frozen"] = dict(lifetimes=len(rows),
                     episode_mismatches=sum(r["mismatched_episodes"] for r in rows),
                     probe_mismatches=sum(r["mismatched_probes"] for r in rows),
                     probes=sum(r["probes"] for r in rows),
                     rules_written=sum(r["written"] for r in rows),
                     checkpoints_equal=[sum(r.get("checkpoint_equal", False) for r in rows),
                                        sum("checkpoint_equal" in r for r in rows)])
false = defaultdict(Counter)
for r in rows:
    name, condition, seed, arm = r["task"]
    c = false[f"{arm}/{name}"]
    c["false"] += r["false"]
    c["when_blocked"] += r["false_when_blocked"]
    c["on_failed_action"] += r["false_on_failed_action"]
    c["with_hypotheses_alive"] += r["false_with_hypotheses_alive"]
    c["false_yes"] += r["state"]["false_yes"]
    c["false_no"] += r["state"]["false_no"]
    c["lifetimes_with_false"] += r["false"] > 0
    c["lifetimes"] += 1
    c["still_false_under_both_laws_at_end"] += r["state"]["false_under_both_laws"]
    c["wrong_under_best_matching_law_at_end"] += r["state"]["wrong_under_best_matching_law"]
    c["entries_at_end"] += r["state"]["entries"]
out["false_rules"] = {k: dict(v) for k, v in false.items()}
out["false_rules_total_all_arms"] = sum(v["false"] for v in false.values())
by_cond = Counter()
for r in rows:
    if r["task"][3] == "baby":
        by_cond[r["task"][0] + "/" + r["task"][1]] += r["false"]
out["baby_false_by_condition"] = dict(by_cond)
alive_hist = Counter()
ep_hist = Counter()
for r in rows:
    if r["task"][3] == "baby" and r["task"][0] == "sealed":
        for n in r["false_alive_counts"]:
            alive_hist["0" if n == 0 else "1-10" if n <= 10 else "11-100" if n <= 100 else ">100"] += 1
        for e in r["false_episodes"]:
            ep_hist[e // 30 * 30] += 1
out["sealed_baby_false_alive_hypotheses_hist"] = dict(alive_hist)
out["sealed_baby_false_by_episode_bin"] = dict(sorted(ep_hist.items()))

state = {}
for name in ("alpha", "beta", "sealed"):
    for condition in ("stable", "change", "alternate"):
        sel = [r for r in rows if r["task"][0] == name and r["task"][1] == condition
               and r["task"][3] == "baby"]
        died = [r["hypotheses_died_at_episode"] for r in sel]
        state[f"{name}/{condition}"] = dict(
            expressible=sum(r["state"]["expressible"] for r in sel),
            no_hypothesis_left=sum(r["state"]["alive"] == 0 for r in sel),
            alive_median=float(np.median([r["state"]["alive"] for r in sel])),
            died_at_episode_median=(float(np.median([d for d in died if d is not None]))
                                    if any(d is not None for d in died) else None),
            died_at_episode_max=max([d for d in died if d is not None], default=None),
            true_pairs_proven=sum(r["state"]["yes_true"] for r in sel) / sum(r["state"]["true_pairs"] for r in sel),
            true_pairs_believed=sum(r["state"]["believed_true"] for r in sel) / sum(r["state"]["true_pairs"] for r in sel),
            true_pairs_mean=float(np.mean([r["state"]["true_pairs"] for r in sel])),
            choice_top_right=float(np.mean([r["state"]["choice_top_right"] for r in sel])),
            pickle_bytes_max=max(r["state"]["pickle_bytes"] for r in sel),
            contexts=dict(Counter(r["state"]["contexts"] for r in sel)))
out["final_state_baby"] = state


def use(sel):
    changed = reused = total = 0
    for r in sel:
        eps = r["rows"]
        for s in SW:
            created = sum(e["new"] for e in eps[s:s + 10])
            moved = created > 0 or eps[s + 9]["after"] != eps[s - 1]["after"]
            total += 1
            changed += moved
            reused += moved and not created
    return dict(switches=total, changed=changed / total, reused=reused / changed if changed else None,
                new_memories_in_later_blocks=changed - reused,
                new_contexts_whole_lifetime=sum(r["stats"]["new_contexts"] for r in sel),
                failures_120_179=float(np.mean([sum(not e["success"] for e in r["rows"][120:180])
                                                for r in sel])),
                within3=float(np.mean([any(e["success"] for e in r["rows"][s:s + 3])
                                       for r in sel for s in SW])))


for mode in ("prefix", "devfrozen"):
    data = json.loads((AUDIT / f"out_rerun_{mode}.json").read_text())
    res = {}
    for name in ("alpha", "beta", "sealed"):
        for span, lo in (("final", 40000), ("dev", 30000)):
            for arm in ("baby", "ablated", "conventional"):
                sel = [r for r in data if r["task"][0] == name and r["task"][3] == arm
                       and lo < r["task"][2] < lo + 100 and r["task"][1] == "alternate"]
                if sel:
                    res[f"{name}/{span}/{arm}"] = dict(use(sel), false=sum(r["false"] for r in sel),
                                                       n=len(sel))
    out[mode] = res
sel_all = {}
for name in ("alpha", "beta", "sealed"):
    sel = [r for r in rows if r["task"][0] == name and r["task"][1] == "alternate"
           and r["task"][3] == "baby"]
    sel_all[name] = use(sel)
out["frozen_final_alternate_baby"] = sel_all
(AUDIT / "out_rerun_analysis.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
