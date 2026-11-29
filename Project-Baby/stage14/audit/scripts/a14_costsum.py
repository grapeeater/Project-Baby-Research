import json, pickle, sys
import numpy as np
D = pickle.load(open("a14_D.pkl", "rb"))
X = {}
for line in open("a14_cost.jsonl"):
    r = json.loads(line); X[r["name"], r["cond"], r["seed"]] = r["rows"]
L = range(90001, 90013)
def boot(v):
    v = np.asarray(v, float); pk = np.random.default_rng(80000).integers(0, len(v), (10000, len(v)))
    lo, hi = np.percentile(v[pk].mean(1), [2.5, 97.5]); return round(float(v.mean()), 3), round(float(lo), 3), round(float(hi), 3)
def baby(n, c, l): return [(int(r["_s"]), int(r["_a"]), len(r["log"])) for r in D[n, c, l, "baby"]["episodes"]]
def late(rows): return [s for s, a, _ in rows[150:180] if a]
def ret(rows):
    out = []
    for s0 in (120, 130, 140, 150, 160, 170):
        hit = [r for r in rows[s0:s0 + 10] if r[1]][:3]
        if hit: out.append(any(r[0] for r in hit))
    return out
def fail(rows): return sum(a and not s for s, a, _ in rows[120:180])
names = [n for n in ["g1", "g2", "g3", "g7", "g8", "alpha", "beta", "toddler", "s2", "g4", "g5", "g6"] if all((n, c, l) in X for c in ("change", "alternate") for l in L)]
print("complete families", names)
def grp(g, label):
    for who, get in (("XIV", baby), ("XIII", lambda n, c, l: X[n, c, l])):
        la = [x for n in g for l in L for x in late(get(n, "change", l))]
        re = [x for n in g for l in L for x in ret(get(n, "alternate", l))]
        fa = np.mean([fail(get(n, "alternate", l)) for n in g for l in L])
        al = np.mean([s for n in g for l in L for s, a, _ in get(n, "change", l)[90:180] if a])
        first = np.mean([s for n in g for l in L for s, a, _ in get(n, "change", l)[90:120] if a])
        act = np.mean([k for n in g for l in L for c in ("change", "alternate") for _, _, k in get(n, c, l)])
        print(f"  {label:22} {who:5} affected late {np.mean(la):.4f} (n={len(la)}) | returning {np.mean(re):.4f} (n={len(re)}) | failed affected 120-179 per lifetime {fa:.2f} | affected success 90-119 {first:.4f} | actions per episode {act:.2f}")
    d = [np.mean([fail(baby(n, "alternate", l)) - fail(X[n, "alternate", l]) for n in g]) for l in L]
    print("     extra failed affected episodes per lifetime, XIV minus XIII:", boot(d))
for n in names: grp([n], n)
good = [n for n in ["g1", "g2", "g3", "g7", "g8"] if n in names]; fam = [n for n in ["alpha", "beta", "toddler"] if n in names]
if len(good) == 5: grp(good, "reachable fresh (H4)")
if len(fam) == 3: grp(fam, "familiar (H5)")
if len(names) == 12:
    grp(good + fam + ["g4", "g5", "g6"], "all graded")
    g = good + fam + ["g4", "g5", "g6"]
    conv = np.mean([fail([(int(r["_s"]), int(r["_a"]), 0) for r in D[n, "alternate", l, "conventional"]["episodes"]]) for n in g for l in L])
    print("conventional failures", conv, "XIII-learner failures", np.mean([fail(X[n, "alternate", l]) for n in g for l in L]), "XIV", np.mean([fail(baby(n, "alternate", l)) for n in g for l in L]))
