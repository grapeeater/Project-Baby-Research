"""Stage XVIII-b run, replay and verification. The rules are in PROTOCOL.md.

py -3.12 -m stage18b.study final             once, after the worlds and eligibility.json are
                                             committed
py -3.12 -m stage18b.study rehearse <dir> [seeds] [first seed]   the same rows on used worlds
py -3.12 -m stage18b.study replay <dir>      every row but P7 and P8 again, from the record and the
                                             worlds only
py -3.12 -m stage18b.study verify <dir>      runs the new learner again on every lifetime and
                                             schedule: re-measures memory (P7) and requires the
                                             record to be identical (P8)
"""
import gzip
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import ceil
from pathlib import Path

from stage18.run import Transfer, ceiling
from stage18.stress import Twin
from stage18b import eligibility, measure
from stage18b.dev_protect import ALL, worlds_of
from stage18b.run import SCHEDULES, lifetime, switching

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORKERS = 8
ARMS = ("new", "previous", "wiped", "truth")
FROZEN = ("stage18b", "stage18", "stage17", "stage16b", "stage16", "stage15b", "stage15",
          "stage14", "stage13", "stage12", "stage11", "accounting.py")


def four(source, key, seed):
    """(A, B, C, D) and (A, B, C, A's twin), each with their names, for one lifetime set.
    source "sealed": key is the four fresh world names. source "used": key numbers a used set."""
    if source == "sealed":
        names = tuple(key)
        made = [eligibility.load(n)(seed) for n in names]
        worlds = made[:3] + [Transfer(made[0], made[3])]
        twins = made[:3] + [Twin(made[0], made[1])]
        twin_labels = list(names[:3]) + [f"{names[0]}|{names[1]}"]
    else:
        from stage18.dev_locks import worlds_for
        from stage18.study import worlds_for as earlier
        names = ALL[key]
        usable = worlds_of(key, seed)
        if usable is None:
            return None
        twins, twin_labels = usable
        worlds = (earlier("sealed", names, seed) if names[0].startswith("p")
                  else worlds_for(names, seed))
    labels = list(names[:3]) + [f"{names[0]}+{names[3]}"]
    return worlds, labels, twins, twin_labels


def run_life(task):
    source, key, seed, arm = task
    worlds, labels, _, _ = four(source, key, seed)
    row = ceiling(worlds, labels, seed) if arm == "truth" else lifetime(worlds, labels, seed, arm)
    return dict(row, source=source, key=key)


def run_switch(task):
    source, key, seed, kind = task
    _, _, worlds, labels = four(source, key, seed)
    return dict(switching(worlds, labels, seed, kind), source=source, key=key)


def knowledge_of(row):
    """One row's per-task knowledge trace (worlds only, no learner)."""
    worlds, labels, twins, twin_labels = four(row["source"], row["key"], row["seed"])
    if "kind" in row:
        return measure.knowledge(row, twins, twin_labels, row["kind"])
    return measure.knowledge(row, worlds, labels)


def judge(rows, switches, pool):
    traces = list(pool.map(knowledge_of, measure.by_arm(rows, "new")))
    figures, checks = measure.lifetime_rows(rows, traces)
    more, extra = measure.switching_rows(switches, list(pool.map(knowledge_of, switches)))
    # P7 covers every run of the new learner, the switching schedules included
    figures["bytes"] = max([figures["bytes"]] + [row["bytes"] for row in switches])
    checks["P7_memory"] = bool(figures["bytes"] < 16_000_000)
    if rows[0]["source"] == "sealed":
        worlds = {r["key"][0] for r in rows}
        checks["P0_enough_distinct_worlds"] = len(worlds) >= eligibility.MIN_SETS
    return dict(figures, switching=more), dict(checks, **extra)


def work_list(source, keys, seeds):
    usable = [(key, seed) for key, seed in product(keys, seeds)
              if source == "sealed" or worlds_of(key, seed)]
    lives = [(source, key, seed, arm) for (key, seed), arm in product(usable, ARMS)]
    switches = [(source, key, seed, kind) for (key, seed), kind in product(usable, SCHEDULES)]
    return lives, switches


def save(directory, record):
    with gzip.open(directory / "record.json.gz", "wt") as handle:
        json.dump(record, handle)


def load(directory):
    with gzip.open(directory / "record.json.gz", "rt") as handle:
        return json.load(handle)


def evaluate(directory, source, keys, seeds, extra):
    """Run everything, save the record, then judge the saved record."""
    lives, switches = work_list(source, keys, seeds)
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        rows = list(pool.map(run_life, lives, chunksize=1))
        switched = list(pool.map(run_switch, switches, chunksize=1))
        save(directory, dict(extra, source=source, lives=lives, switches=switches, rows=rows,
                             switched=switched))
        record = load(directory)
        figures, checks = judge(record["rows"], record["switched"], pool)
    summary = dict(extra, figures=figures, checks=checks)
    (directory / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


def rehearse(directory, count, first):
    directory.mkdir(parents=True, exist_ok=True)
    evaluate(directory, "used", range(len(ALL)), range(first, first + count), {})


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True,
                          text=True).stdout.strip()


def sealed_unchanged(record):
    for name, entry in record["worlds"].items():
        text = (HERE / "sealed" / f"{name}.py").read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(text).hexdigest() != entry["sha256"]:
            raise SystemExit(f"{name} differs from the file eligibility was recorded for")


def final():
    dirty = git("status", "--porcelain", "--", *FROZEN, ":!stage18b/dev", ":!stage18/dev",
                ":!stage17/dev", ":!stage18/audit", ":!stage17/audit", ":!stage16/dev",
                ":!stage15b/dev")
    if dirty:
        raise SystemExit("Commit before the final run:\n" + dirty)
    head = git("rev-parse", "HEAD")
    record = json.loads((HERE / "eligibility.json").read_text())
    sealed_unchanged(record)
    sets = [list(s) for s in record["sets"]]                   # fixed before any run
    if len(sets) < eligibility.MIN_SETS or len({s[0] for s in sets}) < eligibility.MIN_SETS:
        raise SystemExit("Too few usable sets: no run (PROTOCOL.md, fallback F1)")
    seeds = list(eligibility.SEEDS[:max(eligibility.FEWEST_SEEDS,
                                        ceil(eligibility.LIFETIMES / len(sets)))])
    out = HERE / "results"
    out.mkdir()                                                # the final run happens once
    evaluate(out, "sealed", sets, seeds, dict(commit=head, sets=sets, seeds=seeds))


def check_row(row):
    played = measure.Replay()
    worlds, labels, twins, twin_labels = four(row["source"], row["key"], row["seed"])
    if "kind" in row:
        played.switching(row, twins, twin_labels)
    else:
        played.lifetime(row, worlds, labels)
    return played.tasks, played.questions, played.wrong


def replay(directory):
    record = load(directory)
    if record["source"] == "sealed":
        sealed_unchanged(json.loads((HERE / "eligibility.json").read_text()))
    saved = json.loads((directory / "summary.json").read_text())
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        done = list(pool.map(check_row, record["rows"] + record["switched"]))
        figures, checks = judge(record["rows"], record["switched"], pool)
    tasks, questions, wrong = map(sum, zip(*done))
    again = json.loads(json.dumps(dict(figures=figures, checks=checks)))
    saved = {key: saved[key] for key in again}
    print(f"replayed {tasks} learning tasks and {questions} questions: {wrong} disagree")
    print(f"rows and figures recomputed from the record equal the saved summary: {again == saved}")
    print("not covered by this replay: P7 (memory) and P8 (rerun); see verify")


def verify(directory):
    record = load(directory)
    lives = [t for t in record["lives"] if t[3] == "new"]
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
    if sys.argv[1:] == ["final"]:
        final()
        sys.exit()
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
