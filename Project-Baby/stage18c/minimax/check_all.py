"""Check the Stage XVIII-c learner against every row of the Stage XVIII-b protocol.

The worlds are Stage XVIII-b's, now used worlds, so this is development evidence, never a
formal result.  Everything the protocol measures is recomputed by `stage18b.measure` from a
record made by the Stage XVIII-c learner.

    py -3.12 -m stage18c.check_all [seeds] [first-seed]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from stage18b import measure, study
from stage18b.run import lifetime, switching
from stage18c.learner import Contextual

HERE = Path(__file__).resolve().parent
WORKERS = 6
ARMS = ("new", "previous", "wiped", "truth")
SCHEDULES = ("protect", "cycle6", "cycle12", "twin")


def sets():
    record = json.loads((HERE.parent / "stage18b" / "eligibility.json").read_text())
    return [list(s) for s in record["sets"]]


def run_life(task):
    names, seed, arm = task
    worlds, labels, _, _ = study.four("sealed", names, seed)
    row = lifetime(worlds, labels, seed, arm, make=Contextual)
    return dict(row, source="sealed", key=list(names))


def run_switch(task):
    names, seed, kind = task
    _, _, worlds, labels = study.four("sealed", names, seed)
    return dict(switching(worlds, labels, seed, kind, make=Contextual),
                source="sealed", key=list(names))


def knowledge_of(row):
    worlds, labels, twins, twin_labels = study.four("sealed", row["key"], row["seed"])
    if "kind" in row:
        return measure.knowledge(row, twins, twin_labels, row["kind"])
    return measure.knowledge(row, worlds, labels)


def main(argv):
    count = int(argv[0]) if argv else 1
    first = int(argv[1]) if len(argv) > 1 else 98001
    seeds = list(range(first, first + count))
    names = sets()
    lives = [(n, s, arm) for n in names for s in seeds for arm in ARMS]
    switches = [(n, s, k) for n in names for s in seeds for k in SCHEDULES]
    print(f"{len(names)} sets, {len(seeds)} seeds, {len(lives)} lifetimes, "
          f"{len(switches)} schedules", flush=True)
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        rows = list(pool.map(run_life, lives, chunksize=1))
        switched = list(pool.map(run_switch, switches, chunksize=1))
        traces = list(pool.map(knowledge_of, measure.by_arm(rows, "new")))
        figures, checks = measure.lifetime_rows(rows, traces)
        more, extra = measure.switching_rows(switched, list(pool.map(knowledge_of, switched)))
    figures = dict(figures, switching=more)
    checks = dict(checks, **extra)
    figures["bytes"] = max([figures["bytes"]] + [r["bytes"] for r in switched])
    checks["P7_memory"] = bool(figures["bytes"] < 16_000_000)
    out = HERE / "dev" / f"check-all-{first}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(dict(figures=figures, checks=checks), indent=1) + "\n")
    print(json.dumps(dict(checks=checks), indent=1))
    print("knowledge:", json.dumps(figures["knowledge"], indent=1))
    for kind, entry in figures["switching"].items():
        print(kind, "established ever false:", entry["established_ever_false"],
              "| success:", round(entry["success"], 4),
              "| facts established at end:", round(entry["facts_established_at_end"], 1))
    print("raw", out)


if __name__ == "__main__":
    main(sys.argv[1:])
