"""Recompute every registered row of Stages XV, XVb, XVI, XVIb and XVII from the raw saved rows,
with the audit's own arithmetic (no stage `summarize` or `checks` is imported).

py -3.12 stage17/audit/a_tables.py
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def mean(v):
    v = list(v)
    return sum(v) / len(v) if v else None


def low(d):
    v = np.asarray(d, float)
    pk = np.random.default_rng(80_000).integers(0, len(v), (10_000, len(v)))
    return float(np.percentile(v[pk].mean(1), 2.5))


def pct(x):
    return "none" if x is None else f"{100 * x:.2f}%"


def belief(folder, arms):
    d = json.load(open(ROOT / folder / "results" / "final-1.json"))
    un = {"g4", "g5", "f4"}
    print(f"\n== {folder}: commit {d['summary']['commit'][:7]}, recorded checks {d['summary']['checks']}, reproduced {d['summary'].get('reproduced')}")
    for arm in arms:
        mine = [r for r in d["rows"] if r["arm"] == arm]
        reach = [r for r in mine if r["family"] not in un]
        dec = sum(r["by_third"] + r["open_after_three"] for r in reach)
        pr = [p for r in mine for p in r["probes"]]
        silent = [p for r in mine if r["family"] in un for p in r["probes"] if p["links_proven"]]
        sure = [p for p in silent if p["stated"] is not None and p["stated"] >= 0.5]
        print(f" {arm}: lifetimes {len(reach)}+{len(mine) - len(reach)} | S1 wrong-belief lifetimes {sum(r['wrong'] > 0 for r in reach)}"
              f" | S2 {pct(sum(r['by_third'] for r in reach) / dec) if dec else None} of {dec}"
              f" | S3 {mean(r['failed_per_episode'] for r in reach):.3f}"
              f" | S6 probes {pct(mean(p['success'] for r in reach for p in r['probes']))}, false {sum(r['false_rules'] + r['false_facts'] for r in mine)}"
              f" | S5 n {len(silent)} speaks {pct(len(sure) / len(silent)) if silent else None} right {pct(mean(p['success'] for p in sure))}")
        if pr and pr[0]["stated"] is not None:
            for lev in sorted({p["level"] for p in pr}):
                v = [p for p in pr if p["level"] == lev]
                gap = mean(p["stated"] for p in v) - mean(p["success"] for p in v)
                print(f"    level {lev}: n {len(v)} stated {pct(mean(p['stated'] for p in v))} actual {pct(mean(p['success'] for p in v))} gap {100 * gap:+.1f}"
                      f"{'  judged' if len(v) >= 100 else ''}")
            for lo_ in (0.0, 0.2, 0.4, 0.6, 0.8):
                v = [p for p in pr if lo_ <= p["stated"] and (p["stated"] < lo_ + 0.2 or lo_ == 0.8)]
                if v:
                    print(f"    said {lo_:.1f}-{lo_ + 0.2:.1f}: n {len(v)} stated {pct(mean(p['stated'] for p in v))} actual {pct(mean(p['success'] for p in v))}")
            by = {}
            for r in mine:
                for p in r["probes"]:
                    by.setdefault((r["family"], p["level"]), []).append(p)
            worst = sorted(((abs(mean(p["stated"] for p in v) - mean(p["success"] for p in v)), k, len(v)) for k, v in by.items() if len(v) >= 30), reverse=True)[:5]
            print("    largest gaps by world and level (30+ probes):", [(k, n, round(100 * g, 1)) for g, k, n in worst])
    if d.get("change"):
        for arm in arms:
            c = [r for r in d["change"] if r["arm"] == arm]
            print(f" change (reported) {arm}: first30 {pct(mean(x for r in c for x in r['first']))} late {pct(mean(x for r in c for x in r['late']))}")


def reaches(values, target=0.9, window=10):
    for k in range(window, len(values) + 1):
        if sum(values[k - window:k]) / window >= target - 1e-9:
            return k
    return None


def adapt(folder, judged=None):
    d = json.load(open(ROOT / folder / "results" / "final-1.json"))
    judged = d["summary"]["judged"] if judged is None else judged
    worlds = sorted({r["family"] for r in d["rows"]})
    print(f"\n== {folder}: commit {d['summary']['commit'][:7]}, judged {d['summary']['judged']}, recorded checks {d['summary']['checks']}, reproduced {d['summary'].get('reproduced')}")

    def table(rows):
        ch = [r for r in rows if r["condition"] == "change"]
        al = [r for r in rows if r["condition"] == "alternate"]
        first = [ok for r in ch for a, ok, _ in r["episodes"][90:120] if a]
        late = [ok for r in ch for a, ok, _ in r["episodes"][150:] if a]
        seqs = [[ok for a, ok, _ in r["episodes"][90:] if a] for r in ch]
        curve = [mean(s[k] for s in seqs if len(s) > k) for k in range(max(map(len, seqs), default=0))]
        ret = []
        for r in al:
            for s0 in (120, 130, 140, 150, 160, 170):
                hit = [ok for a, ok, _ in r["episodes"][s0:s0 + 10] if a]
                if hit:
                    ret.append(hit[0])
        own = sorted(reaches(s) or 999 for s in seqs)
        return dict(A1=pct(mean(first)), A2=reaches(curve), median_own=own[len(own) // 2] if own else None,
                    never=sum(x == 999 for x in own), A3=pct(mean(late)), A4=pct(mean(ret)), n_ret=len(ret),
                    A5=pct(mean(x for r in ch for x in r["probes"])),
                    A6=sum(r["false_rules"] + r["false_facts"] for r in rows),
                    stable_first90=pct(mean(ok for r in ch for _, ok, _ in r["episodes"][60:90])))
    for arm in ("child", "previous", "new"):
        mine = [r for r in d["rows"] if r["arm"] == arm]
        if judged:
            print(f" {arm} judged:", table([r for r in mine if r["family"] in judged]))
        if arm == "new":
            for n in worlds:
                print(f"    {n}:", table([r for r in mine if r["family"] == n]))
        else:
            print(f" {arm} all worlds:", table(mine))
    # lifetime-level lower bounds for the two pooled rows nearest their bars
    new = [r for r in d["rows"] if r["arm"] == "new" and r["family"] in judged and r["condition"] == "change"]
    if new:
        per = [mean(ok for a, ok, _ in r["episodes"][90:120] if a) for r in new]
        per = [x for x in per if x is not None]
        print(f" A1 by lifetime: mean {pct(mean(per))}, 95% lower bound {pct(low(per))}, lifetimes under 75%: {sum(x < 0.75 for x in per)} of {len(per)}")


def planning():
    d = json.load(open(ROOT / "stage17" / "results" / "final-1.json"))
    judged = d["summary"]["judged"]
    rows = d["rows"]
    print(f"\n== stage17: commit {d['summary']['commit'][:7]}, judged {judged}, reproduced {d['summary']['reproduced']}")
    print(" recorded checks all true:", all(d["summary"]["checks"].values()), len(d["summary"]["checks"]))
    for arm in ("child", "previous", "new", "unlearned", "untrained"):
        mine = [r for r in rows if r["arm"] == arm and r["family"] in judged]

        def ev(kind):
            return [t for r in mine for t in r["tests"][kind]]
        solved = [t for k in ("short", "long", "order_trap") for t in ev(k) if t["solved"]]
        looks = ev("look")
        print(f" {arm}: lifetimes {len(mine)} | short {pct(mean(t['success'] for t in ev('short')))} | long {pct(mean(t['success'] for t in ev('long')))}"
              f" lowest world {pct(min(mean(t['success'] for r in mine if r['family'] == n for t in r['tests']['long']) for n in judged))}"
              f" | setback {pct(mean(t['success'] for t in ev('setback') if t['hit']))} (hit {sum(t['hit'] for t in ev('setback'))})"
              f" | order {pct(mean(t['success'] for t in ev('order_trap')))} | route trap {pct(mean(t['success'] for t in ev('route_trap')))}"
              f" | shortest route {pct(mean(t['chosen'] for t in ev('route_length')))} | free long {pct(mean(t['success'] for t in ev('free_long')))}"
              f" | free setback {pct(mean(t['success'] for t in ev('free_setback') if t['hit']))}"
              f" | ratio {mean(t['used'] / t['shortest'] for t in solved) if solved else None}"
              f" | slowest {max(t.get('slowest_s', 0) for r in mine for k in r['tests'] for t in r['tests'][k]):.3f}"
              + (f" | looks needed {pct(mean(t['looked'] for t in looks if t['depends']))} not {pct(mean(t['looked'] for t in looks if not t['depends']))} look success {pct(mean(t['success'] for t in looks))}" if looks else ""))
    tab = {(r["family"], r["seed"], r["arm"]): r for r in rows if r["family"] in judged}
    for kind, over, field in (("order_trap", "child", "success"), ("route_trap", "child", "success"), ("route_length", "child", "chosen"),
                              ("order_trap", "unlearned", "success"), ("route_trap", "unlearned", "success"), ("route_length", "unlearned", "chosen")):
        diff = [mean(t[field] for t in tab[f, s, "new"]["tests"][kind]) - mean(t[field] for t in tab[f, s, over]["tests"][kind])
                for f, s, a in tab if a == "new"]
        print(f" gain {kind} over {over}: mean {100 * mean(diff):.1f} lower bound {100 * low(diff):.1f}")
    new = [r for r in rows if r["arm"] == "new" and r["family"] in judged]
    print(" Z1 false:", sum(r["false_rules"] + r["false_facts"] + r["false_locks"] for r in rows), "| Z2 peak bytes", max(r["bytes"] or 0 for r in rows),
          "| locks known mean/min", mean(r["locks_known"] for r in new), min(r["locks_known"] for r in new), "| not built", sum(sum(r["not_built"].values()) for r in rows))
    for at in ("5", "20", "50"):
        print(f" curve {at}: order {pct(mean(r['curve'][at]['order_trap'] for r in new))} route {pct(mean(r['curve'][at]['route_trap'] for r in new))}")
    print(" per world, new: " + "; ".join(f"{n} order {pct(mean(t['success'] for r in new if r['family'] == n for t in r['tests']['order_trap']))} trap {pct(mean(t['success'] for r in new if r['family'] == n for t in r['tests']['route_trap']))}" for n in judged))
    weak = sorted((min(mean(t.get("success", t.get("chosen")) for t in r["tests"][k]) for k in ("short", "long", "order_trap", "route_trap", "look", "free_long")), r["family"], r["seed"]) for r in new)[:5]
    print(" weakest lifetimes (lowest test kind):", [(f, s, round(v, 2)) for v, f, s in weak])
    print(" child per world: " + "; ".join(f"{n} order {pct(mean(t['success'] for r in rows if r['arm'] == 'child' and r['family'] == n for t in r['tests']['order_trap']))} long {pct(mean(t['success'] for r in rows if r['arm'] == 'child' and r['family'] == n for t in r['tests']['long']))}" for n in judged))
    print(" unfinished training tasks per lifetime: " + str({a: mean(r["unfinished_training"] for r in rows if r["arm"] == a) for a in ("child", "previous", "new")}))


if __name__ == "__main__":
    belief("stage15", ("child", "new"))
    belief("stage15b", ("child", "previous", "new"))
    adapt("stage16", None)
    adapt("stage16b", None)
    planning()
