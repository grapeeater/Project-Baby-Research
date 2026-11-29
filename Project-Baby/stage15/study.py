"""py -3.12 -m stage15.study development | final"""
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from stage15.measure import ARMS, checks, run, run_change, summarize

HERE = Path(__file__).resolve().parent
REACHABLE = ("alpha", "g7", "f6", "s2")
UNREACHABLE = ("g4", "g5", "f4")
# previously used worlds throughout; the seeds of each run are new for that run
DEVELOPMENT = dict(reachable=range(72001, 72013), unreachable=range(72001, 72007))
FINAL = dict(reachable=range(92001, 92061), unreachable=range(92001, 92025))


CHANGE_SEEDS = range(93001, 93013)
SAMPLED = 16                      # lifetimes rerun to confirm the records reproduce


def tasks(seeds):
    return ([(n, s, a) for n, s, a in product(REACHABLE, seeds["reachable"], ARMS)]
            + [(n, s, a) for n, s, a in product(UNREACHABLE, seeds["unreachable"], ARMS)])


def git(*args):
    return subprocess.run(["git", *args], cwd=HERE.parent, check=True,
                          capture_output=True, text=True).stdout.strip()


def main(mode):
    seeds = dict(development=DEVELOPMENT, final=FINAL)[mode]
    head = None
    if mode == "final":
        dirty = git("status", "--porcelain", "--", "stage15", "stage14", "stage13", "stage12",
                    ":!stage15/dev")
        if dirty:
            raise SystemExit("Commit before the final run:\n" + dirty)
        head = git("rev-parse", "HEAD")
    out = HERE / ("results" if mode == "final" else "dev")
    out.mkdir(exist_ok=mode != "final")
    with ProcessPoolExecutor(max_workers=8) as pool:
        work = tasks(seeds)
        rows = list(pool.map(run, work, chunksize=1))
        extra = {}
        if mode == "final":
            changed = list(pool.map(run_change, list(product(REACHABLE, CHANGE_SEEDS, ARMS)),
                                    chunksize=1))
            picked = work[::max(1, len(work) // SAMPLED)][:SAMPLED]
            again = list(pool.map(run, picked, chunksize=1))
            first = {(r["family"], r["seed"], r["arm"]): r for r in rows}
            extra = dict(change=changed, reproduced=all(
                r == first[r["family"], r["seed"], r["arm"]] for r in again))
    summary = summarize(rows, set(UNREACHABLE))
    summary["commit"] = head
    summary["checks"] = checks(summary)
    if extra:
        def mean(values):
            return sum(values) / len(values) if values else None

        summary["adaptation_cost"] = {a: dict(
            first_30_affected=mean([x for r in extra["change"] if r["arm"] == a
                                    for x in r["first"]]),
            late_affected=mean([x for r in extra["change"] if r["arm"] == a for x in r["late"]]),
            false_rules=sum(r["false_rules"] for r in extra["change"] if r["arm"] == a))
            for a in ARMS}
        summary["reproduced"] = extra["reproduced"]
    stamp = 1
    while (out / f"{mode}-{stamp}.json").exists():      # development runs are all kept
        stamp += 1
    (out / f"{mode}-{stamp}.json").write_text(
        json.dumps(dict(summary=summary, rows=rows, change=extra.get("change"))))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
