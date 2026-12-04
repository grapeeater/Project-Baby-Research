"""Stage XVIII-c development runs and checks. Used worlds only: nothing here is a formal result.

py -3.12 -m stage18c.study compare <dir> [workers] [learner] [--keep-parts]
                                            the same lifetimes, schedules and seeds as the Stage
                                            XVIII-b formal run, judged by Stage XVIII-b's rows.
                                            learner: `c` (stage18c/learner.py) or `branch`
                                            (stage18c/learner_branch.py). Each finished run is
                                            kept, so running it again resumes
py -3.12 -m stage18c.study replay <dir> [workers]     every row but P7 and P8 again, without the learner
py -3.12 -m stage18c.study verify <dir> [workers] [repeat_parts]     runs every new-learner lifetime and schedule again

The `previous` and `truth` rows are read from the Stage XVIII-b formal record: the first learner
and the worlds are unchanged, and the second needs no learner of hers.

Workers default to three: the owner's operational limit for development runs on this computer.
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
from stage18c.learner_branch import Branching
from stage18c.learner_switch import Switching
from stage18c.learner_fix import Fixed
from stage18c.learner_campaign import EvidenceRouting
from stage18c.final.learner import CLASSES as FINAL

HERE = Path(__file__).resolve().parent
WORKERS = 3
REUSED = ("previous", "truth")
LEARNERS = dict(c=Contextual, branch=Branching, switch=Switching, fix=Fixed,
                evidencerouting=EvidenceRouting)
LEARNERS.update(FINAL)                      # final campaign candidates (stage18c/final)


def run_life(task):
    source, key, seed, arm, name = task
    worlds, labels, _, _ = xviiib.four(source, key, seed)
    row = lifetime(worlds, labels, seed, arm, make=lambda _="baby": LEARNERS[name]("baby"))
    return dict(row, source=source, key=key)


def run_switch(task):
    source, key, seed, kind, name = task
    _, _, worlds, labels = xviiib.four(source, key, seed)
    row = switching(worlds, labels, seed, kind, make=lambda _="baby": LEARNERS[name]("baby"))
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


def compare(directory, workers=WORKERS, name="c", keep_parts=False):
    if name not in LEARNERS:
        raise SystemExit(f"unknown learner {name}: {sorted(LEARNERS)}")
    parts = directory / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    formal = xviiib.load(xviiib.HERE / "results")
    lives = [tuple(task) + (name,) for task in formal["lives"] if task[3] not in REUSED]
    switches = [tuple(task) + (name,) for task in formal["switches"]]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = collect(pool, parts, lives)
        switched = collect(pool, parts, switches)
        rows += [r for r in formal["rows"] if r["arm"] in REUSED]
        xviiib.save(directory, dict(learner=name, source="sealed", rows=rows, switched=switched))
        record = xviiib.load(directory)
        figures, checks = xviiib.judge(record["rows"], record["switched"], pool)
    summary = dict(note="development on used worlds", learner=name, figures=figures, checks=checks)
    (directory / "summary.json").write_text(json.dumps(summary, indent=1) + chr(10))
    if not keep_parts:
        shutil.rmtree(parts)                # everything in it is now in the record
    print(json.dumps(summary, indent=1))


def verify(directory, workers=WORKERS, parts=None):
    record = xviiib.load(directory)
    name = record.get("learner", "c")
    lives = [(r["source"], r["key"], r["seed"], r["arm"]) for r in record["rows"]
             if r["arm"] not in REUSED]
    switches = [(r["source"], r["key"], r["seed"], r["kind"]) for r in record["switched"]]
    saved = [r for r in record["rows"] if r["arm"] not in REUSED] + record["switched"]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        if parts is None:
            again = list(pool.map(run_life, [t + (name,) for t in lives], chunksize=1))
            again += list(pool.map(run_switch, [t + (name,) for t in switches], chunksize=1))
        else:
            if parts.resolve() == (directory / "parts").resolve():
                raise ValueError("independent verification requires its own output directory")
            parts.mkdir(parents=True, exist_ok=True)
            again = collect(pool, parts, [t + (name,) for t in lives])
            again += collect(pool, parts, [t + (name,) for t in switches])
    # memory size is measured, not part of what she did
    strip = lambda r: {k: v for k, v in json.loads(json.dumps(r)).items() if k != "bytes"}
    same = sum(strip(a) == strip(b) for a, b in zip(again, saved))
    print(f"{same} of {len(saved)} runs identical; largest memory"
          f" {max(r['bytes'] for r in again):,} bytes")


def replay(directory, workers=WORKERS):
    """Stage XVIII-b's replay row, with a worker count this computer's owner allows."""
    record = xviiib.load(directory)
    if record["source"] == "sealed":
        xviiib.sealed_unchanged(json.loads((xviiib.HERE / "eligibility.json").read_text()))
    saved = json.loads((directory / "summary.json").read_text())
    with ProcessPoolExecutor(max_workers=workers) as pool:
        done = list(pool.map(xviiib.check_row, record["rows"] + record["switched"]))
        figures, checks = xviiib.judge(record["rows"], record["switched"], pool)
    tasks, questions, wrong = map(sum, zip(*done))
    again = json.loads(json.dumps(dict(figures=figures, checks=checks)))
    saved = {key: saved[key] for key in again}
    print(f"replayed {tasks} learning tasks and {questions} questions: {wrong} disagree")
    print(f"rows and figures recomputed from the record equal the saved summary: {again == saved}")
    print("not covered by this replay: P7 (memory) and P8 (rerun); see verify")


def main(argv):
    mode, directory = argv[0], Path(argv[1])
    if mode == "compare":
        workers = int(argv[2]) if len(argv) > 2 else WORKERS
        name = argv[3] if len(argv) > 3 else "c"
        compare(directory, workers, name, keep_parts="--keep-parts" in argv[4:])
    elif mode == "verify":
        verify(directory, int(argv[2]) if len(argv) > 2 else WORKERS,
               Path(argv[3]) if len(argv) > 3 else None)
    elif mode == "replay":
        replay(directory, int(argv[2]) if len(argv) > 2 else WORKERS)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
