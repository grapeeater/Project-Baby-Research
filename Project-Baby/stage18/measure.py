"""Stage XVIII measures, from lifetime records of the three arms.

new       the Stage XVIII learner
previous  the Stage XVII learner (one memory): what happens without this stage
wiped     a new learner at every switch (the handoff's control); its D curve is the learner new
          to D that the transfer target compares with
"""
import numpy as np

REACH = 0.9
DRAWS = 10_000


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def reaches(curve):
    """Learning tasks in D until success on D's probes first reaches 90%, or None."""
    return next((k for k, v in enumerate(curve) if v >= REACH - 1e-9), None)


def transfer(new, wiped, key="curve"):
    """Pooled over lifetimes: tasks to 90% for each, and the share saved with a 95% lower bound
    from resampling lifetimes."""
    mine = np.array([r["visits"][4][key] for r in new])
    other = np.array([r["visits"][4][key] for r in wiped])
    beyond = mine.shape[1]

    def count(table):
        k = reaches(table.mean(0))
        return beyond if k is None else k

    rng = np.random.default_rng(80_000)
    saved = []
    for _ in range(DRAWS):
        picks = rng.integers(0, len(mine), len(mine))
        base = count(other[picks])
        saved.append(1.0 - count(mine[picks]) / max(1, base))
    return dict(tasks=reaches(mine.mean(0)), tasks_new_learner=reaches(other.mean(0)),
                saved=1.0 - count(mine) / max(1, count(other)),
                saved_low=float(np.percentile(saved, 2.5)),
                curve=[round(float(v), 4) for v in mine.mean(0)],
                curve_new_learner=[round(float(v), 4) for v in other.mean(0)])


def by_arm(rows, arm):
    out = [r for r in rows if r["arm"] == arm]
    return sorted(out, key=lambda r: (tuple(r["sets"]), r["seed"]))


def summarize(rows):
    out = {}
    for arm in ("new", "previous", "wiped"):
        mine = by_arm(rows, arm)
        if not mine:
            continue

        def visit(i):
            return [r["visits"][i] for r in mine]

        entry = out[arm] = dict(
            lifetimes=len(mine),
            late_by_visit=[mean(x for v in visit(i) for x in v["success"][-30:])
                           for i in range(5)],
            left_a=mean(v["probes_after"] for v in visit(0)),
            back_in_a=mean(v["probes_before"] for v in visit(3)),
            a_after_b_c=mean(v["a_probes"] for v in visit(2)),
            return_first_10=mean(x for v in visit(3) for x in v["success"][:10]),
            wrong_world=sum(v["wrong_actions"] for r in mine for v in r["visits"])
            / max(1, sum(v["actions"] for r in mine for v in r["visits"])),
            false_kept=sum(v["false_kept"] for r in mine for v in r["visits"]),
            false_at_visit_end=sum(v["false_at_end"] for r in mine for v in r["visits"]),
            false_working_peak=max(v["false_working"] for r in mine for v in r["visits"]),
            memories=sorted(r["visits"][-1]["memories"] for r in mine),
            peak_bytes=max(r.get("bytes", 0) for r in mine),
            strict=dict(left_a=mean(v["probes_after_strict"] for v in visit(0)),
                        back_in_a=mean(v["probes_before_strict"] for v in visit(3)),
                        a_after_b_c=mean(v["a_probes_strict"] for v in visit(2))))
        entry["a_drop"] = entry["left_a"] - entry["a_after_b_c"]
        entry["strict"]["a_drop"] = entry["strict"]["left_a"] - entry["strict"]["a_after_b_c"]
    if by_arm(rows, "new") and by_arm(rows, "wiped"):
        out["transfer"] = transfer(by_arm(rows, "new"), by_arm(rows, "wiped"))
        out["transfer_strict"] = transfer(by_arm(rows, "new"), by_arm(rows, "wiped"),
                                          "curve_strict")
    return out


def checks(out):
    """The handoff's Stage XVIII targets, judged on the new learner."""
    new, moved = out["new"], out["transfer"]
    return dict(
        P1_return_probes=bool(new["back_in_a"] >= 0.90
                              and new["left_a"] - new["back_in_a"] <= 0.05),
        P2_return_first_10=bool(new["return_first_10"] >= 0.90),
        P3_transfer=bool(moved["tasks"] is not None and moved["saved"] >= 0.5
                         and moved["saved_low"] > 0.25),
        P4_no_interference=bool(new["a_drop"] <= 0.03),
        P5_wrong_world=bool(new["wrong_world"] < 0.02),
        P6_no_false_knowledge=bool(new["false_kept"] == 0 and new["false_at_visit_end"] == 0),
        P7_memory=bool(new["peak_bytes"] < 16_000_000))
