"""Stage XVIII-b run, replay and verification. Nothing here runs on fresh worlds yet: the protocol
is a proposal awaiting the owner's approval (PROPOSAL.md).

py -3.12 -m stage18b.study rehearse <dir> [seeds] [first seed]   all rows on used worlds
py -3.12 -m stage18b.study replay <dir>      every row but P7 and P8 again, from the record and the
                                             worlds only
py -3.12 -m stage18b.study verify <dir>      runs the new learner again on every lifetime and
                                             schedule: re-measures memory (P7) and requires the
                                             record to be identical (P8)
"""
import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from stage18.run import ceiling
from stage18b import measure
from stage18b.dev_protect import ALL, worlds_of
from stage18b.run import SCHEDULES, lifetime, switching

WORKERS = 8
ARMS = ("new", "previous", "wiped", "truth")


def four(k, seed):
    """(A, B, C, D) and (A, B, C, A's twin), with their names, for one used lifetime set."""
    from stage18.dev_locks import worlds_for
    from stage18.study import worlds_for as sealed
    names = ALL[k]
    twin = worlds_of(k, seed)
    if twin is None:
        return None
    worlds = sealed("sealed", names, seed) if names[0].startswith("p") else worlds_for(names, seed)
    labels = list(names[:3]) + [f"{names[0]}+{names[3]}"]
    return worlds, labels, twin[0], twin[1]


def run_life(task):
    k, seed, arm = task
    worlds, labels, _, _ = four(k, seed)
    return ceiling(worlds, labels, seed) if arm == "truth" else lifetime(worlds, labels, seed, arm)


def run_switch(task):
    k, seed, kind = task
    _, _, worlds, labels = four(k, seed)
    return dict(switching(worlds, labels, seed, kind), set=k)


def knowledge_of(row):
    """One row's per-task knowledge trace (worlds only, no learner)."""
    if "kind" in row:
        _, _, worlds, labels = four(row["set"], row["seed"])
        return measure.knowledge(row, worlds, labels, row["kind"])
    worlds, labels, _, _ = four(index_of(row), row["seed"])
    return measure.knowledge(row, worlds, labels)


def index_of(row):
    sets = tuple(row["sets"][:3]) + (row["sets"][3].split("+")[1],)
    return ALL.index(sets)


def judge(rows, switches, pool):
    traces = list(pool.map(knowledge_of, measure.by_arm(rows, "new")))
    figures, checks = measure.lifetime_rows(rows, traces)
    more, extra = measure.switching_rows(switches, list(pool.map(knowledge_of, switches)))
    # P7 covers every run of the new learner, the switching schedules included
    figures["bytes"] = max([figures["bytes"]] + [row["bytes"] for row in switches])
    checks["P7_memory"] = bool(figures["bytes"] < 16_000_000)
    return dict(figures, switching=more), dict(checks, **extra)


def work_list(seeds):
    lives = [(k, seed, arm) for k, seed, arm in product(range(len(ALL)), seeds, ARMS)
             if worlds_of(k, seed)]
    switches = [(k, seed, kind) for k, seed, kind in product(range(len(ALL)), seeds, SCHEDULES)
                if worlds_of(k, seed)]
    return lives, switches


def save(directory, record):
    with gzip.open(directory / "record.json.gz", "wt") as handle:
        json.dump(record, handle)


def load(directory):
    with gzip.open(directory / "record.json.gz", "rt") as handle:
        return json.load(handle)


def rehearse(directory, count, first):
    directory.mkdir(parents=True, exist_ok=True)
    lives, switches = work_list(range(first, first + count))
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        rows = list(pool.map(run_life, lives, chunksize=1))
        switched = list(pool.map(run_switch, switches, chunksize=1))
        save(directory, dict(lives=lives, switches=switches, rows=rows, switched=switched))
        record = load(directory)
        figures, checks = judge(record["rows"], record["switched"], pool)
    summary = dict(figures=figures, checks=checks)
    (directory / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


def check_row(row):
    played = measure.Replay()
    if "kind" in row:
        _, _, worlds, labels = four(row["set"], row["seed"])
        played.switching(row, worlds, labels)
    else:
        worlds, labels, _, _ = four(index_of(row), row["seed"])
        played.lifetime(row, worlds, labels)
    return played.tasks, played.questions, played.wrong


def replay(directory):
    record = load(directory)
    saved = json.loads((directory / "summary.json").read_text())
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        done = list(pool.map(check_row, record["rows"] + record["switched"]))
        figures, checks = judge(record["rows"], record["switched"], pool)
    tasks, questions, wrong = map(sum, zip(*done))
    again = json.loads(json.dumps(dict(figures=figures, checks=checks)))
    print(f"replayed {tasks} learning tasks and {questions} questions: {wrong} disagree")
    print(f"rows and figures recomputed from the record equal the saved summary: {again == saved}")
    print("not covered by this replay: P7 (memory) and P8 (rerun); see verify")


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
    print(f"P7: largest learned memory, re-measured: {max(r['bytes'] for r in rows + switched):,}"
          f" bytes (recorded {max(r['bytes'] for r in before):,})")


if __name__ == "__main__":
    mode, where = sys.argv[1], Path(sys.argv[2])
    if mode == "rehearse":
        rehearse(where, int(sys.argv[3]) if len(sys.argv) > 3 else 2,
                 int(sys.argv[4]) if len(sys.argv) > 4 else 78001)
    elif mode == "replay":
        replay(where)
    elif mode == "verify":
        verify(where)
    else:
        raise SystemExit(__doc__)
