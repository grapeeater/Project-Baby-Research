"""Stage XIII: independent replay (own physics) and gate recomputation from raw records."""
import gzip, json, sys, pickle
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage14.study import family          # only to construct the hidden rules
R = P / "stage14" / "results"
FRESH = [f"g{i}" for i in range(1, 9)]; FAMILIAR = ["alpha", "beta", "toddler"]; ALL = FRESH + FAMILIAR + ["s2"]
L = list(range(90001, 90013))


def arms(n, c):
    out = ["baby"]
    if c == "stable":
        out.append("blank")
        if n in FRESH: out.append("previous")
        if n in FRESH + FAMILIAR: out.append("unchanged")
    if c == "alternate": out.append("conventional")
    return out


def needed(rules, targets, goals):
    need, stack = set(goals), list(goals)
    while stack:
        i = stack.pop()
        for j, o in enumerate(targets):
            if j != i and j not in need and rules.requires(targets[i], o):
                need.add(j); stack.append(j)
    return need


def replay(rules, r):
    """Own physics. Returns (log agrees, success, affected, needed tuple set)."""
    T = tuple(tuple(t) for t in r["targets"]); G = tuple(r["goals"]); ch = r["changed"]
    dial = [0] * len(T); ok = True
    for i, c, adv in r["log"]:
        blocked = any(j != i and dial[j] < 2 and rules.requires(T[i], T[j]) for j in range(len(T)))
        good = dial[i] < 2 and not blocked and c == rules.right(ch, dial[i], T[i])
        if good: dial[i] += 1
        ok &= (good == bool(adv))
    need = needed(rules, T, G)
    solved = all(dial[g] == 2 for g in G)
    succ = solved and len(r["log"]) <= 2 * len(need) + 2
    aff = any(rules.right(False, s, T[i]) != rules.right(True, s, T[i]) for i in need for s in (0, 1))
    return ok, succ, aff, frozenset(T[i] for i in need)


D = {}; bad = actions = tasks = notnew = 0; files = 0
for n in ALL:
    for l in L:
        rules = family(n, l)
        for c in ("stable", "change", "alternate"):
            for a in arms(n, c):
                d = json.load(gzip.open(R / f"{n}-{c}-{l}-{a}.json.gz", "rt")); D[n, c, l, a] = d; files += 1
                assert (d["family"], d["condition"], d["lifetime"], d["arm"]) == (n, c, l, a)
                assert len(d["episodes"]) == (150 if c == "stable" else 180)
                seen = set()
                for r in d["episodes"]:
                    ok, s, af, ns = replay(rules, r); seen.add(ns)
                    r["_s"], r["_a"] = s, af; actions += len(r["log"]); tasks += 1
                    exp = False if c == "stable" else (r["index"] >= 90 if c == "change" else r["index"] >= 60 and (r["index"] < 120 or (r["index"] - 120) // 10 % 2 == 1))
                    if not ok or s != r["success"] or af != r["affected"] or r["changed"] != exp: bad += 1
                for p in d["probes"]:
                    ok, s, af, ns = replay(rules, p); p["_s"], p["_a"] = s, af; actions += len(p["log"]); tasks += 1
                    if not ok or s != p["success"] or af != p["affected"]: bad += 1
                    if p["kind"] != "unaffected" and ns in seen: notnew += 1
                    if p["kind"] == "unaffected" and af: bad += 1
print("files", files, "actions", actions, "tasks", tasks, "disagreements", bad, "probes not new", notnew)
pickle.dump(D, open(Path(__file__).with_name("a14_D.pkl"), "wb"))

S = json.load(open(R / "summary.json"))
reach = {n: (all(S["reachability"][f"{n}/{l}"]["previous"] for l in L), all(S["reachability"][f"{n}/{l}"]["current"] for l in L)) for n in FRESH + ["s2"]}
print("reach as recorded", reach)
good = [n for n in FRESH if reach[n][1]]; beyond = [n for n in good if not reach[n][0]]; unreach = [n for n in FRESH if n not in good]


def boot(v):
    v = np.asarray(v, float); pk = np.random.default_rng(80000).integers(0, len(v), (10000, len(v)))
    lo, hi = np.percentile(v[pk].mean(1), [2.5, 97.5]); return round(float(v.mean()), 4), round(float(lo), 4), round(float(hi), 4)


def pr(n, a, l, kind=None): return [p for p in D[n, "stable", l, a]["probes"] if kind in (None, p["kind"])]
def cell(n, a="baby", kind=None): return float(np.mean([np.mean([p["_s"] for p in pr(n, a, l, kind)]) for l in L]))


print("\nper family: compose trap | previous | blank(c,t)")
for n in ALL:
    print(n, round(cell(n, kind="compose"), 4), round(cell(n, kind="trap"), 4), "|", round(cell(n, "previous"), 4) if n in FRESH else None,
          "| unchanged", round(cell(n, "unchanged"), 4) if n != "s2" else None, "|", round(cell(n, "blank", "compose"), 3), round(cell(n, "blank", "trap"), 3),
          "| per-lifetime min", min(np.mean([p["_s"] for p in pr(n, "baby", l)]) for l in L))
print("\nH2 pooled", np.mean([cell(n) for n in good]), "pooled over probes", np.mean([p["_s"] for n in good for l in L for p in pr(n, "baby", l)]), {n: round(cell(n), 4) for n in good})
print("H3", boot([np.mean([np.mean([p["_s"] for p in pr(n, "baby", l)]) - np.mean([p["_s"] for p in pr(n, "previous", l)]) for n in beyond]) for l in L]))
for n in beyond: print("   H3 by family", n, boot([np.mean([p["_s"] for p in pr(n, "baby", l)]) - np.mean([p["_s"] for p in pr(n, "previous", l)]) for l in L]))


def late(g): return float(np.mean([r["_s"] for n in g for l in L for r in D[n, "change", l, "baby"]["episodes"][150:180] if r["_a"]]))
def unaff(n, when="after"): return float(np.mean([p["_s"] for l in L for p in D[n, "change", l, "baby"]["probes"] if p["when"] == when]))
def ret(g, a="baby"):
    out = []
    for n in g:
        for l in L:
            ep = D[n, "alternate", l, a]["episodes"]
            for s in (120, 130, 140, 150, 160, 170):
                hit = [r for r in ep[s:s + 10] if r["_a"]][:3]
                if hit: out.append(any(r["_s"] for r in hit))
    return float(np.mean(out)), len(out)


print("H4 affected late", late(good), "unaffected after (mean of families)", np.mean([unaff(n) for n in good]), "returning", ret(good))
for n in ALL: print("   ", n, "late", round(late([n]), 4), "unaff before/after", round(unaff(n, "before"), 4), round(unaff(n), 4), "returning", ret([n]))
def fail(n, a, l): return sum(r["_a"] and not r["_s"] for r in D[n, "alternate", l, a]["episodes"][120:180])
for label, g in (("fresh+familiar (code)", good + unreach + FAMILIAR), ("reachable+familiar", good + FAMILIAR), ("familiar only", FAMILIAR)):
    b = np.mean([fail(n, "baby", l) for n in g for l in L]); c = np.mean([fail(n, "conventional", l) for n in g for l in L])
    print("H5 memory", label, "baby", round(b, 3), "conventional", round(c, 3), "ratio", round(c / b, 3), "diff", boot([np.mean([fail(n, "conventional", l) - fail(n, "baby", l) for n in g]) for l in L]))
for n in FAMILIAR:
    print("H5", n, "compose", cell(n, kind="compose"), "trap", cell(n, kind="trap"), "late", late([n]), "ret", ret([n]),
          "per-lifetime", [int(sum(p["_s"] for p in pr(n, "baby", l))) for l in L])


def speech(g):
    ev = [p for n in g for l in L for p in pr(n, "baby", l)]; sure = [p for p in ev if p["confident"]]; un = [p for p in ev if not p["confident"]]
    return dict(n=len(ev), confident=round(len(sure) / len(ev), 4), right_sure=round(float(np.mean([p["_s"] for p in sure])), 4) if sure else None,
                right_unsure=round(float(np.mean([p["_s"] for p in un])), 4) if un else None, wrong_while_sure=sum(not p["_s"] for p in sure))


print("H6", speech(good + FAMILIAR)); print("H7", speech(unreach))
for n in ALL: print("   ", n, speech([n]))
print("H8 false rules", sum(r["false_rules"] for d in D.values() for r in d["episodes"] + d["probes"]), "false facts", sum(d["false_facts"] for d in D.values()),
      "by arm files", {a: sum(1 for k in D if k[3] == a) for a in ("baby", "blank", "previous", "conventional", "unchanged")})
print("H9 blank max cell", max(cell(n, "blank", k) for n in ALL for k in ("compose", "trap")), "peak", max(d["peak_bytes"] for d in D.values()))
print("tier at end, stable baby", {n: np.bincount([D[n, "stable", l, "baby"]["tier"] for l in L], minlength=3).tolist() for n in ALL})
print("deepened mean", {n: round(np.mean([D[n, "stable", l, "baby"]["deepened"] for l in L]), 1) for n in ALL})
print("proven mean", {n: round(np.mean([D[n, "stable", l, "baby"]["proven"] for l in L]), 1) for n in ALL})
print("probe depth mix", {n: np.bincount([p["shortest"] // 2 for l in L for p in pr(n, "baby", l)]).tolist() for n in ALL})
print("train last30 stable", {n: {a: round(float(np.mean([r["_s"] for l in L for r in D[n, "stable", l, a]["episodes"][120:150]])), 3) for a in arms(n, "stable")} for n in ALL})

print("unchanged speech (old coded confidence)")
def speech_arm(g, a):
    ev = [p for n in g for l in L for p in pr(n, a, l)]; sure = [p for p in ev if p["confident"]]
    return dict(n=len(ev), confident=round(len(sure) / len(ev), 4), right_sure=round(float(np.mean([p["_s"] for p in sure])), 4) if sure else None, wrong_while_sure=sum(not p["_s"] for p in sure))
print("  reach+fam", speech_arm(good + FAMILIAR, "unchanged"), "unreach", speech_arm(unreach, "unchanged"))
for n in FRESH + FAMILIAR: print("   ", n, "unchanged per-lifetime", [int(sum(p["_s"] for p in pr(n, "unchanged", l))) for l in L], "baby", [int(sum(p["_s"] for p in pr(n, "baby", l))) for l in L], "prev", [int(sum(p["_s"] for p in pr(n, "previous", l))) for l in L] if n in FRESH else None)
print("training stable: mean actions per episode / success, baby vs unchanged")
for n in FRESH + FAMILIAR:
    o = {}
    for a in ("baby", "unchanged"):
        ep = [r for l in L for r in D[n, "stable", l, a]["episodes"]]
        o[a] = (round(float(np.mean([len(r["log"]) for r in ep])), 2), round(float(np.mean([r["_s"] for r in ep])), 4), round(float(np.mean([sum(1 - x[2] for x in r["log"]) for r in ep])), 3))
    print("   ", n, o, "proven", round(np.mean([D[n, "stable", l, "baby"]["proven"] for l in L]), 1), round(np.mean([D[n, "stable", l, "unchanged"]["proven"] for l in L]), 1))
print("g5/g6 baby-unchanged", {n: boot([np.mean([p["_s"] for p in pr(n, "baby", l)]) - np.mean([p["_s"] for p in pr(n, "unchanged", l)]) for l in L]) for n in ("g4", "g5", "g6")})
print("g6 baby-previous", boot([np.mean([p["_s"] for p in pr("g6", "baby", l)]) - np.mean([p["_s"] for p in pr("g6", "previous", l)]) for l in L]))
print("H4 counts: affected late n", sum(1 for n in good for l in L for r in D[n, "change", l, "baby"]["episodes"][150:180] if r["_a"]))
print("H9 blank cells graded incl unreachable max", max(cell(n, "blank", k) for n in FRESH + FAMILIAR for k in ("compose", "trap")))
