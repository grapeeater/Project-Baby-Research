import json, glob
for f in sorted(glob.glob("a14_fix_*.jsonl")):
    rows = [json.loads(x) for x in open(f)]
    seeds = {r["seed"] for r in rows if r["arm"] == "xiii"} & {r["seed"] for r in rows if r["arm"] == "xiv"}
    line = [f[8:-6], "paired seeds", len(seeds)]
    for a in ("xiii", "xiv"):
        v = [r for r in rows if r["arm"] == a and r["seed"] in seeds]
        if not v: continue
        line += [a, dict(below40=sum(r["ok"] < 40 for r in v), wrong_beliefs=sum(r["fp"] > 0 or r["miss"] > 0 for r in v), probe=round(sum(r["ok"] for r in v) / 40 / len(v), 4), sure=round(sum(r["sure"] for r in v) / 40 / len(v), 3),
                         sure_wrong=sum(r["sure_wrong"] for r in v), false_stored=sum(r["false_stored"] for r in v), train=round(sum(r["train_ok"] for r in v) / 150 / len(v), 4), fails_per_ep=round(sum(r["fails"] for r in v) / 150 / len(v), 3), proven=round(sum(r["proven"] for r in v) / len(v), 1))]
    print(*line)
    bad = [(r["seed"], r["arm"], r["ok"], r["fp"], r["miss"], r["sure"]) for r in rows if r["seed"] in seeds and (r["ok"] < 40 or r["fp"] or r["miss"])]
    if bad and len(bad) < 30: print("    not clean:", bad)
