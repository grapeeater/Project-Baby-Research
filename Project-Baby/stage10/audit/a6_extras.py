"""Audit step 6: small extra measurements. Writes stage10/audit/a6_extras.json only.
Run from Project-Baby:  py -3.12 -B stage10/audit/a6_extras.py
"""
import json, pickle, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent))
from audit_common import ARMS, FAMILIES, FINAL, load_all, needed_targets
R = load_all()
out = {}
sig = lambda r: (frozenset(tuple(m) for m in r["targets"]), tuple(r["targets"][r["goals"][0]]))
n = seen = 0
for f in FAMILIES:
    for c in ("sudden", "gradual"):
        for L in FINAL:
            run = R[f, c, L, "baby"]
            tr = {sig(r) for r in run["episodes"]}
            for r in run["probes"]:
                if r["when"] == "after":
                    n += 1; seen += sig(r) in tr
out["unaffected_after_probes_exact_scene_seen_in_training"] = [seen, n]
for arm in ARMS:
    for f in FAMILIES:
        rows = [r for L in FINAL for r in R[f, "gradual", L, arm]["episodes"][20:40]]
        out[f"{arm}/{f}/gradual/20-39_success"] = sum(r["success"] for r in rows) / len(rows)
        rows = [r for L in FINAL for r in R[f, "stable", L, arm]["episodes"]]
        out[f"{arm}/{f}/stable/all60_success"] = sum(r["success"] for r in rows) / len(rows)
# depth of tasks, to describe 'two or three dependent effects'
out["train_goal_blocked_at_start_share"] = sum(len(needed_targets(r)) > 1 for k, v in R.items() if k[3] == "baby" for r in v["episodes"]) / (192 * 60)
# max number of targets sharing a prerequisite value in any scene (is 'all targets with value' ever >1?)
mx = 0
for k, v in R.items():
    if k[3] != "baby": continue
    for r in v["episodes"] + v["probes"]:
        g = r["law"]["gate_axis"]
        vals = [m[g] for m in r["targets"]]
        mx = max(mx, max(vals.count(x) for x in vals))
out["max_targets_sharing_a_prerequisite_marking_value_in_any_scene"] = mx
try:
    from accounting import resident_bytes
    p = HERE.parent.parent / "stage9" / "checkpoints" / "shift-9102-replayed.pkl"
    obj = pickle.loads(p.read_bytes())
    out["stage9_checkpoint"] = dict(file_bytes=p.stat().st_size, resident_bytes=resident_bytes(obj), type=type(obj).__name__)
except Exception as e:
    out["stage9_checkpoint"] = "could not load: %r" % (e,)
print(json.dumps(out, indent=1))
json.dump(out, open(HERE / "a6_extras.json", "w"), indent=1)
