"""Stage XVIII-c development runs and checks. Used worlds only: nothing here is a formal result.

py -3.12 -m stage18c.study compare <dir> [workers]
                                            the same lifetimes, schedules and seeds as the Stage
                                            XVIII-b formal run, with the new learner, judged by
                                            Stage XVIII-b's rows. Each finished run is
                                            kept, so running it again resumes
py -3.12 -m stage18c.study replay <dir>     every row but P7 and P8 again, without the learner
py -3.12 -m stage18c.study verify <dir>     runs every new-learner lifetime and schedule again

The `previous` and `truth` rows are read from the Stage XVIII-b formal record: the first learner
and the worlds are unchanged, and the second needs no learner of hers.
"""
import gzip
import json
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from stage18b import measure, study as xviiib
from stage18b.run import SCHEDULES, lifetime, switching
from stage18c.learner import Contextual

HERE = Path(__file__).resolve().parent
WORKERS = 7
REUSED = ("previous", "truth")


def run_life(task):
    source, key, seed, arm = task
    worlds, labels, _, _ = xviiib.four(source, key, seed)
    row = lifetime(worlds, labels, seed, arm, make=Contextual)
    return dict(row, source=source, key=key)


def run_switch(task):
    source, key, seed, kind = task
    _, _, worlds, labels = xviiib.four(source, key, seed)
    row = switching(worlds, labels, seed, kind, make=Contextual)
    return dict(row, source=source, key=key)


def one(job):
    """Run one lifetime or schedule unless it is already on disk."""
    parts, task = job
    path = parts / ("-".join(map(str, [task[3], task[2], *task[1]])) + ".json.gz")
    if not path.exists():
        run = run_switch if task[3] in SCHEDULES else run_life
        half = path.with_suffix(".part")
        with gzip.open(half, "wt") as handle:
            json.dump(run(task), handle)
        half.replace(path)                  # never leave a half-written result under its name
    return path


def collect(pool, parts, tasks):
    out = []
    for number, path in enumerate(pool.map(one, [(parts, t) for t in tasks], chunksize=1), 1):
        with gzip.open(path, "rt") as handle:
            out.append(json.load(handle))
        if number % 20 == 0 or number == len(tasks):
            print(f"{number} of {len(tasks)} runs", flush=True)
    return out


def compare(directory, workers=WORKERS):
    parts = directory / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    formal = xviiib.load(xviiib.HERE / "results")
    lives = [task for task in formal["lives"] if task[3] not in REUSED]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = collect(pool, parts, lives)
        switched = collect(pool, parts, formal["switches"])
        rows += [r for r in formal["rows"] if r["arm"] in REUSED]
        xviiib.save(directory, dict(source="sealed", rows=rows, switched=switched))
        record = xviiib.load(directory)
        figures, checks = xviiib.judge(record["rows"], record["switched"], pool)
    summary = dict(note="development on used worlds", figures=figures, checks=checks)
    (directory / "summary.json").write_text(json.dumps(summary, indent=1) + chr(10))
    shutil.rmtree(parts)                    # everything in it is now in the record
    print(json.dumps(summary, indent=1))


def verify(directory):
    record = xviiib.load(directory)
    lives = [(r["source"], r["key"], r["seed"], r["arm"]) for r in record["rows"]
             if r["arm"] not in REUSED]
    switches = [(r["source"], r["key"], r["seed"], r["kind"]) for r in record["switched"]]
    saved = [r for r in record["rows"] if r["arm"] not in REUSED] + record["switched"]
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        again = list(pool.map(run_life, lives, chunksize=1))
        again += list(pool.map(run_switch, switches, chunksize=1))
    # memory size is measured, not part of what she did
    strip = lambda r: {k: v for k, v in json.loads(json.dumps(r)).items() if k != "bytes"}
    same = sum(strip(a) == strip(b) for a, b in zip(again, saved))
    print(f"{same} of {len(saved)} runs identical; largest memory"
          f" {max(r['bytes'] for r in again):,} bytes")


def main(argv):
    mode, directory = argv[0], Path(argv[1])
    if mode == "compare":
        compare(directory, *map(int, argv[2:3]))
    elif mode == "verify":
        verify(directory)
    elif mode == "replay":
        xviiib.replay(directory)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
