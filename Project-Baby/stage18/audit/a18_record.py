"""Smaller questions answered from the saved record alone.

py -3.12 stage18/audit/a18_record.py     writes out_record.txt
"""
import gzip
import json

from a18_common import HERE, ROOT, key_of, play, probe_scenes, scene_for, worlds_for

d = json.load(gzip.open(ROOT / "stage18" / "results" / "final-1.json.gz", "rt"))
new = [r for r in d["rows"] if r["arm"] == "new"]
out = []
# P1 and P4: are they two measurements?
same = sum(r["visits"][2]["a_probes_logs"] == r["visits"][3]["probes_before_logs"] for r in new)
out.append(f"P1 and P4: lifetimes where the examination after B and C and the one on return are action for action identical: {same} of {len(new)}")
# where the strict reading loses questions
pos = [0] * 20
for r in new:
    names = tuple(r["sets"][:3]) + (r["sets"][3].split("+")[1],)
    worlds, labels = worlds_for(names, r["seed"])
    seen = {key_of(worlds[0], scene_for(worlds[0], labels[0], r["seed"], 0, i)) for i in range(120)}
    scenes = probe_scenes(worlds[0], labels[0], r["seed"], seen)
    for q, (sc, lg) in enumerate(zip(scenes, r["visits"][3]["probes_before_logs"]["strict"])):
        pos[q] += 1 - play(worlds[0], sc, lg)[1]
    r["_first_carried_fail"] = [1 - play(worlds[0], sc, lg)[1] for sc, lg in zip(scenes, r["visits"][3]["probes_before_logs"]["carried"])]
out.append(f"strict reading on return: failed questions by position 1-20, of {len(new)} lifetimes: {pos} (total {sum(pos)})")
c = [sum(r["_first_carried_fail"][q] for r in new) for q in range(20)]
out.append(f"persistent reading on return: failed questions by position: {c} (total {sum(c)})")
# first tasks back in A
out.append("first tasks back in A, share solved in time, by task 1-10: " + " ".join(f"{sum(r['visits'][3]['success'][i] for r in new) / len(new):.3f}" for i in range(10)))
for v in range(5):
    out.append(f"visit {v}: first 10 tasks {sum(sum(r['visits'][v]['success'][:10]) for r in new) / (10 * len(new)):.3f}, tasks 11-30 "
               f"{sum(sum(r['visits'][v]['success'][10:30]) for r in new) / (20 * len(new)):.3f}, last 30 {sum(sum(r['visits'][v]['success'][-30:]) for r in new) / (30 * len(new)):.3f};"
               f" wrong-world actions {sum(r['visits'][v]['wrong_actions'] for r in new)} of {sum(r['visits'][v]['actions'] for r in new)};"
               f" tasks with false working notes {sum(x > 0 for r in new for x in r['visits'][v]['false_working_trace'])},"
               f" of which after task 10: {sum(x > 0 for r in new for x in r['visits'][v]['false_working_trace'][10:])}; memories at end {sorted({r['visits'][v]['memories'] for r in new})}")
# D questions: do D learning tasks repeat a question's needed set?
rep = tot = 0
for r in new[::4]:
    names = tuple(r["sets"][:3]) + (r["sets"][3].split("+")[1],)
    worlds, labels = worlds_for(names, r["seed"])
    qs = {key_of(worlds[3], s) for s in probe_scenes(worlds[3], labels[3], r["seed"], set())}
    tr = [key_of(worlds[3], scene_for(worlds[3], labels[3], r["seed"], "curve", i)) for i in range(30)]
    rep += sum(k in qs for k in tr)
    tot += 30
out.append(f"D learning tasks (sampled lifetimes) whose needed set is also a D question: {rep} of {tot}")
st = d["stress"]
for kind in ("plain", "short", "flicker", "twin"):
    m = [r for r in st if r["kind"] == kind]
    out.append(f"stress {kind}: {len(m)} lifetimes, ended with false kept facts {sum(r['kept_end'] > 0 for r in m)}, memories {sorted(r['memories'] for r in m)}")
text = "\n".join(out)
print(text)
open(HERE / "out_record.txt", "w").write(text + "\n")
