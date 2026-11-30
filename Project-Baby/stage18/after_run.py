"""Written after the formal run, to describe it. Reads the saved record only. Nothing here is a
registered measure or changes any row.

py -3.12 -m stage18.after_run
"""
import gzip
import json
from pathlib import Path

import numpy as np

from stage18 import measure

HERE = Path(__file__).resolve().parent


def main():
    with gzip.open(HERE / "results" / "final-1.json.gz", "rt") as handle:
        record = json.load(handle)
    rows = record["rows"]
    new, wiped, truth = (measure.by_arm(rows, arm) for arm in ("new", "wiped", "truth"))
    tables = dict(her=measure.curves(new, "curve"), new_learner=measure.curves(wiped, "curve"),
                  truth=measure.curves(truth, "curve"))

    print("P3 bootstrap, as registered: share of resamples by tasks saved")
    rng = np.random.default_rng(80_000)
    drawn = dict(her=[], truth=[])
    for _ in range(measure.DRAWS):
        picks = rng.integers(0, len(new), len(new))
        base = measure.count(tables["new_learner"][picks])
        for name in drawn:
            drawn[name].append(base - measure.count(tables[name][picks]))
    for name, values in drawn.items():
        values = np.array(values)
        print(f"  {name:6} none or fewer than none: {np.mean(values <= 0):.3%}"
              f"   below zero: {np.mean(values < 0):.3%}   median {np.median(values):.0f}"
              f"   2.5th percentile {np.percentile(values, 2.5):.1f}")

    print("by set (12 lifetimes each): tasks to 90%, her / truth / new learner")
    for names in sorted({tuple(r["sets"]) for r in new}):
        which = [i for i, r in enumerate(new) if tuple(r["sets"]) == names]
        counts = [measure.reaches(tables[k][which].mean(0)) for k in ("her", "truth", "new_learner")]
        print("  ", names[3], counts)

    print("not registered: questions solved over D tasks 0-30, averaged")
    area = {name: table.mean(1) for name, table in tables.items()}
    for name, values in area.items():
        print(f"  {name:11} {values.mean():.1%}")
    gain = area["her"] - area["new_learner"]
    boot = [gain[rng.integers(0, len(gain), len(gain))].mean() for _ in range(measure.DRAWS)]
    print(f"  her minus new learner {gain.mean():.1%}, 95% interval "
          f"{np.percentile(boot, 2.5):.1%} to {np.percentile(boot, 97.5):.1%};"
          f" ahead in {np.sum(gain > 0)} of {len(gain)} lifetimes")

    print("misfiling schedules that ended with false facts in kept memory")
    for r in record["stress"]:
        if r["kept_end"]:
            print("  ", r["kind"], r["sets"], r["seed"], "peak", r["kept_peak"],
                  "owners", r["owners"], "false per memory", r["final_false"])


if __name__ == "__main__":
    main()
