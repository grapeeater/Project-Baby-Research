"""Final campaign analysis (no learner runs). Reads rows written by `stage18c.final.run` and the
saved baseline rows, and judges them by the unchanged measures.

py -3.12 -m stage18c.final.analyze near  <rows.jsonl>... [--base fix=<rows>,evidencerouting=<rows>]
py -3.12 -m stage18c.final.analyze xvi   <rows.jsonl>... [--seeds 72002,72005,72007]
py -3.12 -m stage18c.final.analyze back  <rows.jsonl>...
py -3.12 -m stage18c.final.analyze other <rows.jsonl>...      failed / safety / planning / mix
py -3.12 -m stage18c.final.analyze same  <a.jsonl> <b.jsonl> [arm-a] [arm-b]   row-by-row identity
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
NEAR_BASE = [STAGE / "dev" / "near-fix-branch.jsonl", STAGE / "dev" / "near-evidencerouting.jsonl"]
XVI_BASE = [STAGE / "diagnostic" / "xvi" / "repro" / "r1-batch" / "route-xvi-72001-3-fix.jsonl",
            STAGE / "diagnostic" / "xvi" / "fix-487df4f-72004-72005-72007-72008-72009.jsonl"]
BACK_BASE = [STAGE / "dev" / "route-back-73001-3-fix.jsonl"]
EIGHT = (72001, 72002, 72003, 72004, 72005, 72007, 72008, 72009)


def rows_of(path):
    out = []
    for line in Path(path).open(encoding="utf-8"):
        if line.strip():
            row = json.loads(line)
            out.append(row["result"] if "suite" in row and "result" in row else row)
    return out


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else float("nan")


# ---- look-alike panel ----------------------------------------------------------------
def near_key(r):
    return (tuple(r["key"]), r["seed"], r["share"])


def near(paths, base_paths=NEAR_BASE):
    rows = [r for p in list(base_paths) + list(paths) for r in rows_of(p)]
    by_arm = defaultdict(dict)
    for r in rows:
        by_arm[r["arm"]][near_key(r)] = r          # later files win (candidates after baselines)
    out = {}
    for arm, cases in by_arm.items():
        mine = list(cases.values())
        losses = sorted([list(near_key(r)) + [round(r["a_alone"], 3), round(r["a_acting"], 3)]
                         for r in mine if r["a_acting"] < r["a_alone"] - 1e-9])
        shares = {}
        for share in sorted({r["share"] for r in mine}):
            m = [r for r in mine if r["share"] == share]
            shares[str(share)] = dict(
                n=len(m), false_lifetimes=sum(r["most"] > 0 for r in m),
                d_success=round(mean(r["d_success"] for r in m) / 120, 3),
                d_alone=round(mean(r["d_alone"] for r in m), 3),
                d_acting=round(mean(r["d_acting"] for r in m), 3),
                a_alone=round(mean(r["a_alone"] for r in m), 3),
                a_acting=round(mean(r["a_acting"] for r in m), 3))
        out[arm] = dict(n=len(mine), losses=len(losses), loss_cases=losses,
                        false_lifetimes=sum(r["most"] > 0 for r in mine),
                        a_acting=round(mean(r["a_acting"] for r in mine), 3),
                        a_alone=round(mean(r["a_alone"] for r in mine), 3),
                        d_acting=round(mean(r["d_acting"] for r in mine), 3),
                        d_alone=round(mean(r["d_alone"] for r in mine), 3),
                        by_share=shares)
    return out


def near_paired(paths, a, b, base_paths=NEAR_BASE):
    """Case-by-case differences between two arms on the cases both have."""
    rows = [r for p in list(base_paths) + list(paths) for r in rows_of(p)]
    one = {near_key(r): r for r in rows if r["arm"] == a}
    two = {near_key(r): r for r in rows if r["arm"] == b}
    common = sorted(set(one) & set(two))
    fields = ("a_acting", "a_alone", "d_acting", "d_alone", "d_success", "most")
    diff = []
    for k in common:
        changed = {f: [one[k][f], two[k][f]] for f in fields if one[k][f] != two[k][f]}
        if changed:
            diff.append([list(k), changed])
    return dict(common=len(common), identical=len(common) - len(diff), differing=diff)


# ---- Stage XVI ------------------------------------------------------------------------
def xvi_brief(rows):
    from stage16.measure import checks, summarize
    out = summarize(rows)
    keep = ("first_30", "needed_to_90", "late", "on_return", "unaffected_probes", "false_knowledge")
    brief = {k: (round(out[k], 3) if isinstance(out[k], float) else out[k]) for k in keep}
    c = checks(out)
    return dict(brief, n=len(rows), failing=[k for k, v in c.items() if not v])


def xvi(paths, seeds=None, base_paths=XVI_BASE):
    rows = [r for p in list(base_paths) + list(paths) for r in rows_of(p)]
    by_arm = defaultdict(dict)
    for r in rows:
        by_arm[r["arm"]][(r["family"], r["condition"], r["seed"])] = r
    out = {}
    for arm, cases in by_arm.items():
        mine = [r for r in cases.values() if seeds is None or r["seed"] in seeds]
        have = sorted({r["seed"] for r in mine})
        complete = [s for s in have if sum(r["seed"] == s for r in mine) == 16]
        out[arm] = dict(seeds=complete,
                        pooled=xvi_brief([r for r in mine if r["seed"] in complete]),
                        per_seed={s: xvi_brief([r for r in mine if r["seed"] == s]) for s in complete})
    return out


def xvi_identity(paths, a="fix", b=None, base_paths=XVI_BASE):
    """Which rows of arm b equal arm a's rows exactly (episodes, probes, false facts)."""
    rows = [r for p in list(base_paths) + list(paths) for r in rows_of(p)]
    fields = ("episodes", "probes", "false_facts", "false_rules")
    one = {(r["family"], r["condition"], r["seed"]): r for r in rows if r["arm"] == a}
    two = {(r["family"], r["condition"], r["seed"]): r for r in rows if r["arm"] == b}
    common = sorted(set(one) & set(two))
    same = [k for k in common if all(one[k][f] == two[k][f] for f in fields)]
    return dict(common=len(common), identical=len(same),
                differing=[list(k) for k in common if k not in same])


# ---- changed-rule return ----------------------------------------------------------------
def back(paths, base_paths=BACK_BASE):
    rows = [r for p in list(base_paths) + list(paths) for r in rows_of(p)]
    by_arm = defaultdict(dict)
    for r in rows:
        by_arm[r["arm"]][(r["world"], r["other"], r["seed"])] = r
    out = {}
    for arm, cases in by_arm.items():
        mine = list(cases.values())
        hit = lambda r, n: [ok for affected, ok in r["visits"][3] if affected][:n]
        per = {f"{r['world']}/{r['seed']}": sum(hit(r, 5)) for r in mine}
        out[arm] = dict(n=len(mine),
                        first5_back=round(mean(x for r in mine for x in hit(r, 5)), 3),
                        all_affected_back=round(mean(x for r in mine for x in hit(r, 99)), 3),
                        all30_back=round(mean(ok for r in mine for _, ok in r["visits"][3]), 3),
                        memories=round(mean(r["memories"] for r in mine), 2),
                        per_case_first5=per)
    return out


# ---- the rest ---------------------------------------------------------------------------
def other(paths):
    out = []
    for p in paths:
        for line in Path(p).open(encoding="utf-8"):
            if not line.strip():
                continue
            row = json.loads(line)
            suite, case, result = row["suite"], row["case"], row["result"]
            if suite == "failed":
                out.append(dict(suite=suite, arm=case[0], false_tasks=result["false_tasks"],
                                most=result["most"], success=result["success"],
                                bytes=result["bytes"], established=result["facts_established"]))
            elif suite == "safety":
                out.append(dict(suite=suite, case=case, figures=result["figures"]))
            elif suite == "planning":
                res = result["results"]
                ok = sum(x["success"] for kind in res.values() for x in kind)
                total = sum(len(kind) for kind in res.values())
                out.append(dict(suite=suite, case=case, success=f"{ok}/{total}",
                                shortages=result["shortages"],
                                training_false=result["training_false"]))
            elif suite == "mix":
                out.append(dict(suite=suite, case=case, a_acting=result["a_acting"],
                                d_acting=result["d_acting"], a_alone=result["a_alone"],
                                d_alone=result["d_alone"], most_false=max(result["false"])))
    return out


def same(a, b, arm_a=None, arm_b=None):
    one, two = rows_of(a), rows_of(b)
    if arm_a:
        one = [r for r in one if r.get("arm") == arm_a]
    if arm_b:
        two = [r for r in two if r.get("arm") == arm_b]
    key = lambda r: json.dumps({k: v for k, v in r.items() if k not in ("arm", "events", "route_log")},
                               sort_keys=True)
    return dict(a=len(one), b=len(two), identical=len({key(r) for r in one} & {key(r) for r in two}))


def main(argv):
    mode, rest = argv[0], argv[1:]
    seeds = None
    if "--seeds" in rest:
        seeds = [int(x) for x in rest[rest.index("--seeds") + 1].split(",")]
        rest = rest[:rest.index("--seeds")] + rest[rest.index("--seeds") + 2:]
    if mode == "near":
        result = near(rest)
    elif mode == "xvi":
        result = xvi(rest, seeds)
    elif mode == "back":
        result = back(rest)
    elif mode == "other":
        result = other(rest)
    elif mode == "same":
        result = same(*rest)
    else:
        raise SystemExit(__doc__)
    print(json.dumps(result, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1:])
