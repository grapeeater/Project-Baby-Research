"""Audit step 5: recompute the report's 'After a change' table and other quoted figures from
the raw records with the auditor's code. Writes stage10/audit/a5_report_claims.json only.
Run from Project-Baby:  py -3.12 -B stage10/audit/a5_report_claims.py
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_common import ARMS, FAMILIES, FINAL, apply, load_all, my_success, right_choice

R = load_all()
worlds = json.load(open(HERE / "a1_worlds.json"))

def wrong_context(f, row, other):
    dials, held, n = (0,) * len(row["targets"]), None, 0
    g = row["law"]["gate_axis"]
    for *action, flag in row["log"]:
        if action[0] != "take":
            t = action[1]
            choice = action[2] if action[0] == "press" else held
            need = row["law"]["gate"][row["targets"][t][g]]
            blocked = need is not None and any(m[g] == need and dials[j] != 2
                                               for j, m in enumerate(row["targets"]) if j != t)
            if not flag and dials[t] < 2 and not blocked and \
                    choice == right_choice(other, dials[t], row["targets"][t]):
                n += 1
        dials, held, _ = apply(f, row, dials, held, action)
    return n

table = {}
for arm in ARMS:
    for f in FAMILIES:
        for cond, lo, hi in (("sudden", 30, 60), ("gradual", 20, 60), ("return", 20, 40), ("return", 40, 60)):
            rec = early = acts = later = wc = 0
            for L in FINAL:
                w = worlds[f"{f}/{L}"]
                rows = R[f, cond, L, arm]["episodes"][lo:hi]
                wins = [my_success(f, r)[0] for r in rows]
                start = next((i for i in range(len(wins) - 4) if all(wins[i:i + 5])), None)
                first = len(rows) if start is None else start
                rec += start is not None
                early += sum(not x for x in wins[:first])
                acts += sum(len(r["log"]) for r in rows[:first])
                later += sum(not x for x in wins[first:])
                wc += sum(wrong_context(f, r, w["B"] if r["law"] == w["A"] else w["A"]) for r in rows)
            table[f"{arm}/{f}/{cond}/{lo}-{hi-1}"] = dict(
                recovered=rec, early_failures=early / 24, actions_to_recover=acts / 24,
                later_failures=later / 24, wrong_context=wc / 24)
for k, v in table.items():
    print(f"{k:38}", {a: round(b, 2) for a, b in v.items()})
summary = json.load(open(HERE.parent / "results" / "summary.json"))
mism = [k for k, v in table.items() if any(abs(v[a] - summary["changes"][k][a]) > 1e-9 for a in v if a != "recovered")
        or v["recovered"] != summary["changes"][k]["recovered"]]
print("rows differing from summary.json changes:", mism)
ratios = {f: dict(failures=table[f"baby/{f}/return/40-59"]["early_failures"] / table[f"conventional/{f}/return/40-59"]["early_failures"],
                  actions=table[f"baby/{f}/return/40-59"]["actions_to_recover"] / table[f"conventional/{f}/return/40-59"]["actions_to_recover"])
          for f in FAMILIES}
print("baby/conventional on return:", ratios)
other = dict(cpu_s=sum(r["cpu_s"] for r in R.values()),
             slowest_decision_s=max(e["slowest_decision_s"] for r in R.values() for e in r["episodes"] + r["probes"]),
             max_actions=max(r["actions"] for r in R.values()),
             baby_learning_decisions={k: sum(r["stats"][k] for key, r in R.items() if key[3] == "baby") for k in ("certain", "uncertain_learning", "uncertain_frozen", "stopped", "switches", "new_contexts", "revisions")},
             baby_probe_decisions={k: sum(p["stats"][k] for key, r in R.items() if key[3] == "baby" for p in r["probes"]) for k in ("certain", "uncertain_frozen", "stopped")},
             episodes_where_agent_stopped={a: sum(1 for key, r in R.items() if key[3] == a for e in r["episodes"] + r["probes"] if not e["solved"] and len(e["log"]) < (e["shortest"] + 2 if "kind" in e else 60)) for a in ARMS},
             unsolved_learning_episodes={a: sum(1 for key, r in R.items() if key[3] == a for e in r["episodes"] if not e["solved"]) for a in ARMS},
             baby_failed_learning_episodes_total=sum(1 for key, r in R.items() if key[3] == "baby" for e in r["episodes"] if not e["success"]),
             baby_first10_success=sum(e["success"] for key, r in R.items() if key[3] == "baby" for e in r["episodes"][:10]) / (192 * 10))
print(other)
json.dump(dict(table=table, differs_from_summary=mism, ratios=ratios, other=other), open(HERE / "a5_report_claims.json", "w"), indent=1)
