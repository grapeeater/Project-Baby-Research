"""Stage XVIII-c rehearsal and formal-run harness.

Same worlds, same tasks, same measures and same record format as Stage XVIII-b: the only change
is the learner used by the "new" and "wiped" arms.  The "previous" arm is the Stage XVIII-b
learner, so the cost of the change is measured directly.

    py -3.12 -m stage18c.study rehearse <directory> [seeds] [first-seed]
    py -3.12 -m stage18c.study replay <directory>
    py -3.12 -m stage18c.study verify <directory>
    py -3.12 -m stage18c.study final             # once, after the worlds are frozen

The rehearsal uses Stage XVIII-b's sets, read from `stage18b/eligibility.json`.  Those worlds
were used by Stage XVIII-b's formal run, so the rehearsal is development evidence on used
worlds, never a fresh result.  `final` uses the fresh worlds of `stage18c/eligibility.json`.
"""
import gzip
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from math import ceil
from pathlib import Path

from stage18.run import ceiling
from stage18b import measure, study
from stage18b.learner import Verified
from stage18b.run import lifetime, switching
from stage18c.learner import Contextual

HERE = Path(__file__).resolve().parent
WORKERS = 6
ARMS = ("new", "previous", "wiped", "truth")
SCHEDULES = ("protect", "cycle6", "cycle12", "twin")


def sets():
    """Stage XVIII-b's sets, in the order its eligibility file recorded them."""
    record = json.loads((HERE.parent / "stage18b" / "eligibility.json").read_text())
    return [list(s) for s in record["sets"]]


def run_life(task):
    names, seed, arm = task
    worlds, labels, _, _ = study.four("sealed", names, seed)
    if arm == "truth":
        row = ceiling(worlds, labels, seed)
    else:
        make = Contextual if arm in ("new", "wiped") else Verified
        row = lifetime(worlds, labels, seed, arm, make=make)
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


def work_list(sets, seeds):
    lives = [(list(names), seed, arm)
             for names in sets for seed in seeds for arm in ARMS]
    switches = [(list(names), seed, kind)
                for names in sets for seed in seeds for kind in SCHEDULES]
    return lives, switches


def save(directory, record):
    with gzip.open(directory / "record.json.gz", "wt") as handle:
        json.dump(record, handle)


def load(directory):
    with gzip.open(directory / "record.json.gz", "rt") as handle:
        return json.load(handle)


def judge(rows, switches, pool):
    traces = list(pool.map(knowledge_of, measure.by_arm(rows, "new")))
    figures, checks = measure.lifetime_rows(rows, traces)
    more, extra = measure.switching_rows(switches, list(pool.map(knowledge_of, switches)))
    figures["bytes"] = max([figures["bytes"]] + [row["bytes"] for row in switches])
    checks["P7_memory"] = bool(figures["bytes"] < 16_000_000)
    return dict(figures, switching=more), dict(checks, **extra)


def evaluate(directory, sets, seeds, extra=None):
    directory.mkdir(parents=True, exist_ok=True)
    lives, switches = work_list(sets, seeds)
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        rows = list(pool.map(run_life, lives, chunksize=1))
        switched = list(pool.map(run_switch, switches, chunksize=1))
        save(directory, dict(extra or {}, source="sealed", lives=lives, switches=switches,
                             rows=rows, switched=switched))
        record = load(directory)
        figures, checks = judge(record["rows"], record["switched"], pool)
    summary = dict(extra or {}, figures=figures, checks=checks)
    (directory / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


def replay(directory):
    record = load(directory)
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        done = list(pool.map(study.check_row, record["rows"] + record["switched"]))
        figures, checks = judge(record["rows"], record["switched"], pool)
    tasks, questions, wrong = map(sum, zip(*done))
    print(f"replayed {tasks} learning tasks and {questions} questions: {wrong} disagree")
    saved = json.loads((directory / "summary.json").read_text())
    again = json.loads(json.dumps(dict(figures=figures, checks=checks)))
    print("rows and figures recomputed from the record equal the saved summary:",
          again == {key: saved[key] for key in ("figures", "checks")})


def verify(directory):
    record = load(directory)
    lives = [t for t in record["lives"] if t[2] == "new"]
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        rows = list(pool.map(run_life, lives, chunksize=1))
        switched = list(pool.map(run_switch, record["switches"], chunksize=1))

    def plain(row):
        return json.dumps(dict(json.loads(json.dumps(row)), bytes=0), sort_keys=True)

    before = [r for r in record["rows"] if r["arm"] == "new"] + record["switched"]
    differ = sum(plain(a) != plain(b) for a, b in zip(rows + switched, before))
    print(f"P8: {len(before)} runs of the new learner repeated, {differ} differ")
    print(f"P7: largest learned memory, re-measured: "
          f"{max(r['bytes'] for r in rows + switched):,} bytes "
          f"(recorded {max(r['bytes'] for r in before):,})")


def main(argv):
    mode = argv[0]
    if mode == "rehearse":
        directory = Path(argv[1])
        count = int(argv[2]) if len(argv) > 2 else 1
        first = int(argv[3]) if len(argv) > 3 else 98001
        evaluate(directory, sets(), range(first, first + count))
    elif mode == "replay":
        replay(Path(argv[1]))
    elif mode == "verify":
        verify(Path(argv[1]))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
