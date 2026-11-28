"""Audit step 1: recompute everything that can be recomputed from the raw per-lifetime records.

Run from Project-Baby:  py -3.12 -B stage10/audit/a1_gates.py
Writes stage10/audit/a1_gates.json. Reads results only.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_common import (ARMS, CONDITIONS, FAMILIES, FINAL, interval, law_diff, load_all,  # noqa: E402
                    my_success, needed_targets, right_choice)

R = load_all()
out = {}
assert len(R) == 576 and set(R) == {(f, c, L, a) for f in FAMILIES for c in CONDITIONS
                                    for L in FINAL for a in ARMS}

# ---- 1. replay every row with my physics, recompute shortest and success -------------
bad = Counter()
n_actions = n_rows = 0
for key, run in R.items():
    assert len(run["episodes"]) == 60
    assert [r["index"] for r in run["episodes"]] == list(range(60))
    for row in run["episodes"] + run["probes"]:
        ok, best, rep = my_success(key[0], row)
        row["my_success"], row["my_shortest"] = ok, best
        n_rows += 1
        n_actions += len(row["log"])
        bad["outcome_disagrees"] += not rep["agree"]
        bad["actions_after_goal"] += rep["after"] > 0
        bad["shortest_differs"] += best != row["shortest"]
        bad["success_flag_differs"] += ok != row["success"]
        bad["solved_flag_differs"] += (rep["solved_at"] is not None) != row["solved"]
        bad["actions_field_differs"] += row["actions"] != len(row["log"])
        limit = best + 2 if "kind" in row else 60
        bad["over_budget"] += len(row["log"]) > limit
    bad["actions_total_differs"] += run["actions"] != sum(
        len(r["log"]) for r in run["episodes"] + run["probes"])
    bad["over_12000"] += run["actions"] > 12000
out["replay"] = dict(rows=n_rows, actions=n_actions, problems=dict(bad),
                     max_actions_per_lifetime=max(r["actions"] for r in R.values()))
print("replay", out["replay"])

# ---- 2. identical tasks across arms; law schedule; structure of the change -----------
same = Counter()
for f in FAMILIES:
    for c in CONDITIONS:
        for L in FINAL:
            runs = [R[f, c, L, a] for a in ARMS]
            for part in ("episodes", "probes"):
                lens = {len(r[part]) for r in runs}
                same["row_count_differs"] += len(lens) != 1
                for rows in zip(*(r[part] for r in runs)):
                    sig = {json.dumps([r["targets"], r["goals"], r["items"], r["law"],
                                       r.get("kind"), r.get("when"), r["index"]]) for r in rows}
                    same["task_differs_between_arms"] += len(sig) != 1
                    same["rows_compared"] += 1
out["arms_identical"] = dict(same)
print("arms", dict(same))

sched = Counter()
worlds = {}
for f in FAMILIES:
    for L in FINAL:
        laws = []
        for c in CONDITIONS:
            run = R[f, c, L, "baby"]
            for row in run["episodes"]:
                s = json.dumps(row["law"])
                if s not in laws:
                    laws.append(s)
        sched["lifetimes_with_exactly_two_laws"] += len(laws) == 2
        A = json.loads(json.dumps(R[f, "stable", L, "baby"]["episodes"][0]["law"]))
        B = next(json.loads(s) for s in laws if json.loads(s) != A)
        step, axis, values = law_diff(A, B)
        sched["change_swaps_two_values_at_one_step"] += (
            len(values) == 2 and sorted(A["choice"][step][v] for v in values)
            == sorted(B["choice"][step][v] for v in values))
        worlds[f, L] = dict(A=A, B=B, step=step, axis=axis, values=sorted(values))
        for c in CONDITIONS:
            for row in R[f, c, L, "baby"]["episodes"]:
                i = row["index"]
                isB = row["law"] == B
                assert isB == row["changed"]
                if c == "stable":
                    okk = not isB
                elif c == "sudden":
                    okk = isB == (i >= 30)
                elif c == "return":
                    okk = isB == (20 <= i < 40)
                else:
                    okk = (not isB) if i < 20 else (isB if i >= 40 else True)
                sched["schedule_violations"] += not okk
        g = R[f, "gradual", L, "baby"]["episodes"]
        sched["gradual_B_in_20_39"] += sum(r["changed"] for r in g[20:40])
out["schedule"] = dict(sched)
print("schedule", dict(sched))
# gradual: share of B per episode 20..39 over 48 worlds
share = [sum(R[f, "gradual", L, "baby"]["episodes"][i]["changed"] for f in FAMILIES for L in FINAL) / 48
         for i in range(20, 40)]
out["gradual_share_B_by_episode_20_39"] = share
first_B = [next(i for i, r in enumerate(R[f, "gradual", L, "baby"]["episodes"]) if r["changed"])
           for f in FAMILIES for L in FINAL]
out["gradual_first_changed_episode"] = dict(min=min(first_B), max=max(first_B),
                                            mean=sum(first_B) / len(first_B))

# ---- 3. gates T1, T3, T4, T5 from my own success values ------------------------------
def per_lifetime(f, c, arm, pick):
    vals = []
    for L in FINAL:
        rows = pick(R[f, c, L, arm])
        assert rows, (f, c, L, arm)
        vals.append(sum(r["my_success"] for r in rows) / len(rows))
    return vals


def probes(kind, when):
    def pick(run):
        rows = [r for r in run["probes"] if r["kind"] == kind and r["when"] == when]
        assert len(rows) == 20 and [r["index"] for r in rows] == list(range(20))
        return rows
    return pick


def window(lo, hi):
    return lambda run: run["episodes"][lo:hi]


cats = {}
for arm in ARMS:
    for f in FAMILIES:
        for kind in ("combo", "layout"):
            cats[f"{arm}/{f}/{kind}"] = interval(per_lifetime(f, "stable", arm, probes(kind, "end")))
        for c in ("sudden", "gradual"):
            cats[f"{arm}/{f}/{c}/50-59"] = interval(per_lifetime(f, c, arm, window(50, 60)))
            for when in ("before", "after"):
                cats[f"{arm}/{f}/{c}/unaffected_{when}"] = interval(
                    per_lifetime(f, c, arm, probes("unaffected", when)))
        cats[f"{arm}/{f}/return/40-59"] = interval(per_lifetime(f, "return", arm, window(40, 60)))
        cats[f"{arm}/{f}/stable/50-59"] = interval(per_lifetime(f, "stable", arm, window(50, 60)))
out["categories_mean_low_high"] = cats

gen = [f"{f}/{k}" for f in FAMILIES for k in ("combo", "layout")]
ret = [f"{f}/{c}" for f in FAMILIES for c in ("sudden/unaffected_after", "gradual/unaffected_after",
                                             "return/40-59")]
pooled_n = pooled_k = 0
for f in FAMILIES:
    for L in FINAL:
        for r in R[f, "stable", L, "baby"]["probes"]:
            pooled_n += 1
            pooled_k += r["my_success"]
gates = {}
for arm in ARMS:
    t1 = dict(pooled=None, lows={k: cats[f"{arm}/{k}"][1] for k in gen},
              means={k: cats[f"{arm}/{k}"][0] for k in gen})
    n = k = 0
    for f in FAMILIES:
        for L in FINAL:
            for r in R[f, "stable", L, arm]["probes"]:
                n += 1
                k += r["my_success"]
    t1["pooled"] = k / n
    t1["pooled_counts"] = [k, n]
    t1["passed"] = t1["pooled"] >= 0.9 and all(v >= 0.8 for v in t1["lows"].values())
    t3 = {f"{f}/{c}": cats[f"{arm}/{f}/{c}/50-59"][0] for f in FAMILIES for c in ("sudden", "gradual")}
    t4 = {k: cats[f"{arm}/{k}"][0] for k in ret}
    gates[arm] = dict(T1=t1, T3=dict(values=t3, passed=all(v >= 0.8 for v in t3.values())),
                      T4=dict(values=t4, passed=all(v >= 0.85 for v in t4.values())))
blank = {k: cats[f"blank/{k}"][0] for k in gen + ret}
gates["T5"] = dict(blank=blank, passed=all(v < 0.5 for v in blank.values()),
                   blank_max_single_lifetime={
                       k: max(per_lifetime(k.split("/")[0], "return", "blank", window(40, 60)))
                       for k in ret if k.endswith("40-59")})
# stored two_sources (the implementer's flag; recomputed independently in a2)
combos = [r for f in FAMILIES for L in FINAL for r in R[f, "stable", L, "baby"]["probes"]
          if r["kind"] == "combo" and r["my_success"]]
gates["T2_stored_flag"] = dict(successful=len(combos), share=sum(r["two_sources"] for r in combos) / len(combos))
gates["T6_stored"] = dict(violations=sum(r["violations"] for k, r in R.items() if k[3] == "baby"),
                          violations_all_arms=sum(r["violations"] for r in R.values()))
gates["memory_stored_peak"] = max(r["peak_bytes"] for k, r in R.items() if k[3] == "baby")
out["gates"] = gates
print(json.dumps(gates, indent=1))

# failures of baby in gated windows, listed
fails = []
for f in FAMILIES:
    for c, lo, hi in (("sudden", 50, 60), ("gradual", 50, 60), ("return", 40, 60)):
        for L in FINAL:
            for r in R[f, c, L, "baby"]["episodes"][lo:hi]:
                if not r["my_success"]:
                    fails.append([f, c, L, r["index"], r["actions"], r["my_shortest"], r["solved"]])
out["baby_failures_in_gated_windows"] = fails
print("baby failures in gated windows", fails)

# ---- 4. are the tasks what they are claimed to be? -----------------------------------
st = Counter()
detail = defaultdict(list)
for f in FAMILIES:
    for L in FINAL:
        w = worlds[f, L]
        A, B = w["A"], w["B"]
        g = A["gate_axis"]
        train_pairs = set()
        for c in CONDITIONS:
            for r in R[f, c, L, "baby"]["episodes"]:
                train_pairs |= {tuple(m) for m in r["targets"]}
        st["worlds"] += 1
        st["train_pairs_distinct_total"] += len(train_pairs)
        run = R[f, "stable", L, "baby"]
        lay = [r for r in run["probes"] if r["kind"] == "layout"]
        com = [r for r in run["probes"] if r["kind"] == "combo"]
        held = set()
        for r in lay:
            need = needed_targets(r)
            for j, m in enumerate(r["targets"]):
                if j in need:
                    held.add(tuple(m))
                    st["layout_needed_target_seen_in_training"] += tuple(m) in train_pairs
                else:
                    st["layout_distractor_targets"] += 1
                    st["layout_distractor_seen_in_training"] += tuple(m) in train_pairs
        st["heldout_pairs_used_distinct"] += len(held)
        detail["heldout_used_per_world"].append(len(held))
        # every scene: goal blocked at start, depth
        for kind, rows in (("layout", lay), ("combo", com)):
            sigs = set()
            for r in rows:
                need = needed_targets(r)
                st[f"{kind}_depth_{len(need)}"] += 1
                st[f"{kind}_n_targets_{len(r['targets'])}"] += 1
                sigs.add((frozenset(tuple(m) for m in r["targets"]), tuple(r["targets"][r["goals"][0]])))
            st[f"{kind}_distinct_scenes"] += len(sigs)
            detail[f"{kind}_distinct_per_world"].append(len(sigs))
        # combo novelty against the 60 training episodes of this lifetime (stable)
        tr_exact, tr_chain = set(), set()
        for r in run["episodes"]:
            need = needed_targets(r)
            tr_exact.add((frozenset(tuple(m) for m in r["targets"]), tuple(r["targets"][r["goals"][0]])))
            tr_chain.add(frozenset(tuple(r["targets"][j]) for j in need))
            st[f"train_depth_{len(need)}"] += 1
        for r in com:
            need = needed_targets(r)
            e = (frozenset(tuple(m) for m in r["targets"]), tuple(r["targets"][r["goals"][0]])) in tr_exact
            ch = frozenset(tuple(r["targets"][j]) for j in need) in tr_chain
            r["seen_exact"], r["seen_chain"] = e, ch
            st["combo_total"] += 1
            st["combo_exact_scene_seen_in_training"] += e
            st["combo_needed_chain_seen_in_training"] += ch
            st["combo_novel_chain_success"] += (not ch) and r["my_success"]
            st["combo_novel_chain_total"] += not ch
            st["combo_all_pairs_seen_in_training"] += all(tuple(m) in train_pairs for m in r["targets"])
        # unaffected probes
        for c in ("sudden", "gradual"):
            pr = R[f, c, L, "baby"]["probes"]
            before = [r for r in pr if r["when"] == "before"]
            after = [r for r in pr if r["when"] == "after"]
            st["unaffected_before_after_same_tasks"] += all(
                (x["targets"], x["goals"], x["items"]) == (y["targets"], y["goals"], y["items"])
                for x, y in zip(before, after))
            st["unaffected_before_under_A"] += all(r["law"] == A for r in before)
            st["unaffected_after_under_B"] += all(r["law"] == B for r in after)
            sigs = set()
            for r in after:
                st["unaffected_probe_rows"] += 1
                st["unaffected_has_changed_value"] += any(m[w["axis"]] in w["values"] for m in r["targets"])
                st["unaffected_any_right_choice_differs"] += any(
                    right_choice(A, s, m) != right_choice(B, s, m) for m in r["targets"] for s in (0, 1))
                st[f"unaffected_depth_{len(needed_targets(r))}"] += 1
                st["unaffected_pairs_all_seen_in_training"] += all(tuple(m) in train_pairs for m in r["targets"])
                sigs.add((frozenset(tuple(m) for m in r["targets"]), tuple(r["targets"][r["goals"][0]])))
            detail[f"unaffected_distinct_per_world_{c}"].append(len(sigs))
            # first changed episode vs. the 'before' probe: nothing to check from the file
        # how often do gated-window episodes need a changed relation?
        for c, lo, hi in (("sudden", 50, 60), ("gradual", 50, 60), ("return", 40, 60),
                          ("sudden", 30, 50), ("return", 20, 40)):
            for arm in ARMS:
                for r in R[f, c, L, arm]["episodes"][lo:hi]:
                    need = needed_targets(r)
                    touched = any(r["targets"][j][w["axis"]] in w["values"] for j in need)
                    k = f"{arm}/{c}/{lo}-{hi - 1}/" + ("needs_changed_rule" if touched else "untouched")
                    st[k + "/n"] += 1
                    st[k + "/success"] += r["my_success"]
out["structure"] = dict(st)
out["structure_detail"] = {k: dict(min=min(v), max=max(v), mean=sum(v) / len(v)) for k, v in detail.items()}
for k in sorted(st):
    print(f"{k:60} {st[k]}")
print(out["structure_detail"])

# blank success by task depth, to see what T5 measures
bd = Counter()
for f in FAMILIES:
    for L in FINAL:
        for r in R[f, "return", L, "blank"]["episodes"][40:60]:
            d = len(needed_targets(r))
            bd[f"{f}/depth{d}/n"] += 1
            bd[f"{f}/depth{d}/success"] += r["my_success"]
out["blank_return_40_59_by_depth"] = dict(bd)
print(dict(bd))

json.dump(out, open(HERE / "a1_gates.json", "w"), indent=1)
json.dump({f"{f}/{L}": w for (f, L), w in worlds.items()}, open(HERE / "a1_worlds.json", "w"))
