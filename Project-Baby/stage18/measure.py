"""Stage XVIII measures, from the records of four arms.

new       the Stage XVIII learner
previous  the Stage XVII learner (one memory): what happens without this stage
wiped     a new learner at every switch (the handoff's control); its D curve is the learner new
          to D that the transfer target compares with
truth     D only: a learner handed D's true prerequisite and lock rules (the ceiling)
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


def count(table):
    """reaches() of the pooled curve; a curve that never gets there counts as one task beyond."""
    k = reaches(table.mean(0))
    return table.shape[1] if k is None else k


def curves(rows, key):
    """[lifetimes x tasks] from lifetime records (D is their last visit) or ceiling records."""
    return np.array([r[key] if r["arm"] == "truth" else r["visits"][4][key] for r in rows])


def saved(tasks, tasks_new_learner):
    return 1.0 - tasks / max(1, tasks_new_learner)


def transfer(new, wiped, truth, key="curve"):
    """Tasks to 90% from the curves pooled over lifetimes, the share of a new learner's tasks that
    she and the ceiling each save, and 95% intervals from resampling lifetimes (each draw takes the
    same lifetimes for all three)."""
    names = [(tuple(r["sets"]), r["seed"]) for r in new]
    for other in (wiped, truth):
        if [(tuple(r["sets"]), r["seed"]) for r in other] != names:
            raise ValueError("The arms are not the same lifetimes")
    tables = dict(mine=curves(new, key), new=curves(wiped, key), truth=curves(truth, key))
    counts = {name: count(table) for name, table in tables.items()}
    rng = np.random.default_rng(80_000)
    draws = dict(mine=[], truth=[])
    for _ in range(DRAWS):
        picks = rng.integers(0, len(new), len(new))
        base = count(tables["new"][picks])
        for name in draws:
            draws[name].append(saved(count(tables[name][picks]), base))
    ratios = [m / t for m, t in zip(draws["mine"], draws["truth"]) if t > 0]
    reached = {name: reaches(table.mean(0)) for name, table in tables.items()}
    measurable = bool(reached["new"] is not None and reached["truth"] is not None
                      and counts["new"] > counts["truth"])
    mine_saved = saved(counts["mine"], counts["new"])
    truth_saved = saved(counts["truth"], counts["new"])
    return dict(
        lifetimes=len(new), tasks=reached["mine"], tasks_new_learner=reached["new"],
        tasks_truth=reached["truth"],
        tasks_saved=counts["new"] - counts["mine"],
        truth_tasks_saved=counts["new"] - counts["truth"],
        saved=mine_saved, saved_low=float(np.percentile(draws["mine"], 2.5)),
        truth_saved=truth_saved, truth_saved_low=float(np.percentile(draws["truth"], 2.5)),
        measurable=measurable,
        ratio=mine_saved / truth_saved if measurable else None,
        ratio_interval=[float(np.percentile(ratios, 2.5)), float(np.percentile(ratios, 97.5))]
        if ratios else None,
        draws_with_no_ratio=DRAWS - len(ratios),
        curve=[round(float(v), 4) for v in tables["mine"].mean(0)],
        curve_new_learner=[round(float(v), 4) for v in tables["new"].mean(0)],
        curve_truth=[round(float(v), 4) for v in tables["truth"].mean(0)])


def transfer_revised(moved):
    """The registered target (PROTOCOL.md): the comparison is measurable, she reaches 90%, she
    saves at least 80% as many tasks as the ceiling does, and the 95% lower bound of her saving is
    above zero. Whole task counts are compared (5 x hers >= 4 x the ceiling's): no rounding."""
    return bool(moved["measurable"] and moved["tasks"] is not None
                and 5 * moved["tasks_saved"] >= 4 * moved["truth_tasks_saved"]
                and moved["saved_low"] > 0)


def transfer_original(moved):
    """The handoff's target as first written: at most half the tasks, lower bound of the saving
    over 25%. Reported; it no longer decides the stage."""
    return bool(moved["tasks"] is not None and moved["tasks_new_learner"] is not None
                and 2 * moved["tasks"] <= moved["tasks_new_learner"] and moved["saved_low"] > 0.25)


def longest_run(trace):
    best = run = 0
    for value in trace:
        run = run + 1 if value else 0
        best = max(best, run)
    return best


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

        every = [v for r in mine for v in r["visits"]]
        entry = out[arm] = dict(
            lifetimes=len(mine),
            late_by_visit=[mean(x for v in visit(i) for x in v["success"][-30:])
                           for i in range(5)],
            left_a=mean(v["probes_after"] for v in visit(0)),
            back_in_a=mean(v["probes_before"] for v in visit(3)),
            a_after_b_c=mean(v["a_probes"] for v in visit(2)),
            return_first_10=mean(x for v in visit(3) for x in v["success"][:10]),
            return_by_task=[mean(v["success"][i] for v in visit(3)) for i in range(10)],
            wrong_world=sum(v["wrong_actions"] for v in every)
            / max(1, sum(v["actions"] for v in every)),
            false_kept=sum(v["false_kept"] for v in every),
            false_at_visit_end=sum(v["false_at_end"] for v in every),
            # temporary misfiling: in working notes, checked after every task
            misfiled_peak=max(v["false_working"] for v in every),
            misfiled_longest_tasks=max(longest_run(v["false_working_trace"]) for v in every),
            misfiled_share_of_tasks=mean(x > 0 for v in every for x in v["false_working_trace"]),
            memories=sorted(r["visits"][-1]["memories"] for r in mine),
            peak_bytes=max(r["bytes"] for r in mine),
            false_kept_after_d_curve=sum(r["visits"][4].get("curve_false_kept", 0) for r in mine),
            strict=dict(left_a=mean(v["probes_after_strict"] for v in visit(0)),
                        back_in_a=mean(v["probes_before_strict"] for v in visit(3)),
                        a_after_b_c=mean(v["a_probes_strict"] for v in visit(2))))
        entry["a_drop"] = entry["left_a"] - entry["a_after_b_c"]
        entry["strict"]["a_drop"] = entry["strict"]["left_a"] - entry["strict"]["a_after_b_c"]
        if arm == "previous" and "curve" in mine[0]["visits"][4]:
            old = curves(mine, "curve")
            entry["d_curve"] = [round(float(v), 4) for v in old.mean(0)]
            entry["d_tasks"] = reaches(old.mean(0))
    new, wiped, truth = (by_arm(rows, arm) for arm in ("new", "wiped", "truth"))
    if new and wiped and truth:
        out["transfer"] = transfer(new, wiped, truth)
        out["transfer_strict"] = transfer(new, wiped, truth, "curve_strict")
    return out


def checks(out):
    """The Stage XVIII targets, judged on the new learner. P3 is the revised transfer target."""
    new = out["new"]
    return dict(
        P1_return_probes=bool(new["back_in_a"] >= 0.90 - 1e-9
                              and new["left_a"] - new["back_in_a"] <= 0.05 + 1e-9),
        P2_return_first_10=bool(new["return_first_10"] >= 0.90 - 1e-9),
        P3_transfer_revised=transfer_revised(out["transfer"]),
        P4_no_interference=bool(new["a_drop"] <= 0.03 + 1e-9),
        P5_wrong_world=bool(new["wrong_world"] < 0.02),
        P6_no_false_knowledge=bool(new["false_kept"] == 0 and new["false_at_visit_end"] == 0),
        P7_memory=bool(new["peak_bytes"] < 16_000_000))
