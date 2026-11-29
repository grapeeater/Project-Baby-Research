"""Stage XVII final run. The rules are in PROTOCOL.md.

py -3.12 -m stage17.study final      after the worlds and eligibility.json are committed
"""
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path

from stage17 import eligibility, measure

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORKERS = 8
SAMPLED = 16
MIN_WORLDS = 4
MEMORY_CEILING = 16_000_000
FROZEN = ("stage17", "stage16b", "stage16", "stage15b", "stage15", "stage14", "stage13",
          "stage12", "stage11", "accounting.py")


def family(name, seed):
    return eligibility.load(name)(seed)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def checks(summary, gains, worlds_judged, rows):
    new, free_previous = summary["new"], summary["previous"]
    untrained = summary["untrained"]

    def at_least(value, bar):
        return value is not None and value >= bar

    def above(name):
        return gains[name]["low"] is not None and gains[name]["low"] > 0

    return dict(
        Q0_enough_new_worlds=len(worlds_judged) >= MIN_WORLDS,
        # abilities she already had, kept as requirements
        R1_long_without_locks=bool(at_least(new["free_long"], 0.85) and all(
            at_least(v, 0.75) for v in new["free_long_by_world"].values())),
        R2_setback_without_locks=bool(at_least(new["free_setback"], 0.80)),
        R3_no_loss_without_locks=bool(
            new["free_long"] >= free_previous["free_long"] - 0.02
            and new["free_setback"] >= free_previous["free_setback"] - 0.02),
        R4_short_tasks=bool(at_least(new["short"], 0.95)),
        # planning
        P1_long_with_locks=bool(at_least(new["long"], 0.85) and all(
            at_least(v, 0.75) for v in new["long_by_world"].values())),
        P2_short_to_long_drop=bool(new["short"] - new["long"] <= 0.10),
        P3_setback_with_locks=bool(at_least(new["setback"], 0.80)),
        P4_order_dead_ends=bool(at_least(new["order_trap"], 0.85) and above("order_over_child")),
        P5_route_dead_ends=bool(at_least(new["route_trap"], 0.85) and above("trap_over_child")),
        P6_shortest_valid_route=bool(at_least(new["route_length"], 0.80)
                                     and above("length_over_child")),
        P7_actions=bool(new["actions_ratio"] is not None and new["actions_ratio"] <= 1.15),
        P8_paid_looks=bool(at_least(new["bought_when_needed"], 0.90)
                           and new["bought_when_not"] is not None
                           and new["bought_when_not"] <= 0.10),
        P9_decision_time=bool(new["slowest_s"] <= 1.0),
        # that experience, not the written planner, is what does it
        L1_lock_knowledge_matters=bool(above("order_over_unlearned")
                                       and above("trap_over_unlearned")),
        L2_planner_alone_fails=bool(untrained["order_trap"] <= 0.20
                                    and untrained["route_trap"] <= 0.20),
        Z1_no_false_knowledge=sum(r["false_rules"] + r["false_facts"] + r["false_locks"]
                                  for r in rows) == 0,
        Z2_memory=max(r["bytes"] or 0 for r in rows) < MEMORY_CEILING)


def comparable(row):
    """A row without its timings, which differ between runs."""
    return dict(row, bytes=None, tests={k: [{x: v for x, v in t.items() if x != "slowest_s"}
                                            for t in ts] for k, ts in row["tests"].items()})


def main():
    dirty = git("status", "--porcelain", "--", *FROZEN, ":!stage17/dev", ":!stage16/dev",
                ":!stage15b/dev")
    if dirty:
        raise SystemExit("Commit before the final run:\n" + dirty)
    head = git("rev-parse", "HEAD")
    record = json.loads((HERE / "eligibility.json").read_text())["worlds"]
    worlds = [n for n in eligibility.FRESH if n in record]
    judged = [n for n in worlds if record[n]["eligible"]]       # fixed before any run
    out = HERE / "results"
    out.mkdir()                                                 # the final run happens once
    work = list(product(judged, eligibility.SEEDS, measure.ARMS))
    run = partial(measure.run, rules_for=family)
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        batches = list(pool.map(run, work, chunksize=1))
        picked = list(range(0, len(work), max(1, len(work) // SAMPLED)))[:SAMPLED]
        again = list(pool.map(run, [work[i] for i in picked], chunksize=1))
    reproduced = all(comparable(a) == comparable(b) for i, batch in zip(picked, again)
                     for a, b in zip(batches[i], batch))
    rows = [row for batch in batches for row in batch]
    summary = dict(commit=head, judged=judged, reproduced=reproduced,
                   **measure.summarize(rows, judged))
    gains = dict(
        order_over_child=measure.gain(rows, judged, "order_trap", "child"),
        trap_over_child=measure.gain(rows, judged, "route_trap", "child"),
        length_over_child=measure.gain(rows, judged, "route_length", "child", "chosen"),
        order_over_unlearned=measure.gain(rows, judged, "order_trap", "unlearned"),
        trap_over_unlearned=measure.gain(rows, judged, "route_trap", "unlearned"))
    summary["gains"] = gains
    summary["checks"] = checks(summary, gains, judged, rows)
    (out / "final-1.json").write_text(json.dumps(dict(summary=summary, rows=rows)))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    if sys.argv[1:] != ["final"]:
        raise SystemExit(__doc__)
    main()
