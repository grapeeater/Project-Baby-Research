"""Independent recomputation of Stage XII gates from raw records, with replay through env physics."""
import gzip, json, sys
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage11.env import Episode, Scene, closure
from stage12.study import family
R = P / "stage12" / "results"
FAM = ("s1", "s2", "s3", "alpha", "beta", "toddler"); UNF = FAM[:3]; COND = ("stable", "change", "alternate"); ARMS = ("baby", "blank", "conventional"); L = range(60001, 60025)
D = {}; bad_replay = 0; actions = 0
def tup(x): return tuple(tuple(t) for t in x)
for f in FAM:
    for l in L:
        rules = family(f, l)
        for c in COND:
            for a in ARMS:
                d = json.load(gzip.open(R / f"{f}-{c}-{l}-{a}.json.gz", "rt")); D[f, c, l, a] = d
                for r in d["episodes"] + d["probes"]:
                    sc = Scene(tup(r["targets"]), tuple(r["goals"])); ep = Episode(rules, sc, r["changed"])
                    ok = all(ep.step((i, ch)) == bool(adv) for i, ch, adv in r["log"]); actions += len(r["log"])
                    need = closure(rules, sc.targets, sc.goals)
                    succ = ep.solved() and len(r["log"]) <= 2 * len(need) + 2
                    aff = any(rules.right(False, s, sc.targets[i]) != rules.right(True, s, sc.targets[i]) for i in need for s in range(2))
                    if not ok or succ != r["success"] or aff != r["affected"]: bad_replay += 1
                    r["_s"], r["_a"] = succ, aff
print("replayed actions", actions, "disagreements", bad_replay)
def boot(v):
    v = np.array(v, float); rng = np.random.default_rng(7); m = v[rng.integers(0, len(v), (10000, len(v)))].mean(1)
    return round(v.mean(), 4), round(float(np.percentile(m, 2.5)), 4)
def pr(f, a, kind, when):
    c = "stable" if when == "end" else "change"
    return [np.mean([p["_s"] for p in D[f, c, l, a]["probes"] if p["kind"] == kind and p["when"] == when]) for l in L]
for a in ARMS:
    print(a, {f"{f}/{k}": boot(pr(f, a, k, "end")) for f in FAM for k in ("compose", "trap")})
print("G1 pooled", np.mean([np.mean(pr(f, "baby", k, "end")) for f in UNF for k in ("compose", "trap")]))
for a in ("baby", "conventional"):
    late = {f: np.mean([r["_s"] for l in L for r in D[f, "change", l, a]["episodes"][150:180] if r["_a"]]) for f in UNF}
    allr = [r["_s"] for f in UNF for l in L for r in D[f, "change", l, a]["episodes"][150:180] if r["_a"]]
    print("G3", a, {k: round(v, 4) for k, v in late.items()}, "pooled", round(np.mean(allr), 4))
    print("G4", a, {f: (boot(pr(f, a, "unaffected", "before"))[0], boot(pr(f, a, "unaffected", "after"))[0]) for f in UNF})
    g5 = {}
    for f in FAM:
        out = []
        for l in L:
            rows = D[f, "alternate", l, a]["episodes"]
            for s in (120, 130, 140, 150, 160, 170):
                hit = [r for r in rows[s:s + 10] if r["_a"]][:3]
                if hit: out.append(any(r["_s"] for r in hit))
        g5[f] = (round(np.mean(out), 4), len(out))
    print("G5", a, g5)
def af(f, a, l): return sum(r["_a"] and not r["_s"] for r in D[f, "alternate", l, a]["episodes"][120:180])
b = np.mean([af(f, "baby", l) for f in FAM for l in L]); c = np.mean([af(f, "conventional", l) for f in FAM for l in L])
print("G6 baby", b, "conventional", c, "diff", boot([np.mean([af(f, "conventional", l) - af(f, "baby", l) for f in FAM]) for l in L]))
print("G7 false rules", sum(r["false_rules"] for d in D.values() for r in d["episodes"] + d["probes"]), "false facts", sum(d["false_facts"] for d in D.values()))
print("peak bytes", max(d["peak_bytes"] for d in D.values()))
print("explanations s2 stable baby", {k: np.mean([D["s2", "stable", l, "baby"]["explanations"][k] for l in L]) for k in ("built", "widest", "surviving", "proven")})
for f in FAM: print("train success last 30 stable", f, {a: round(np.mean([r["_s"] for l in L for r in D[f, "stable", l, a]["episodes"][120:150]]), 3) for a in ARMS})
# probe depth mix and need for prerequisites
for f in UNF: print("probe needed-count mix", f, np.bincount([r["shortest"] // 2 for l in L for r in D[f, "stable", l, "baby"]["probes"]]).tolist())
