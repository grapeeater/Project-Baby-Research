"""py -3.12 -m stage15b.study development | final"""
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from stage15 import measure as xv
from stage15b.measure import ARMS, run, same_behaviour, summarize

HERE = Path(__file__).resolve().parent
REACHABLE = ("alpha", "g7", "f6", "s2")
UNREACHABLE = ("g4", "g5", "f4")
# previously used worlds throughout; the final seeds have never been run
DEVELOPMENT = dict(reachable=range(72001, 72013), unreachable=range(72001, 72007))
FINAL = dict(reachable=range(94001, 94061), unreachable=range(94001, 94025))
SAMPLED = 16                      # lifetimes rerun to confirm the records reproduce
FROZEN = ("stage15b", "stage15", "stage14", "stage13", "stage12", "stage11")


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
        dirty = git("status", "--porcelain", "--", *FROZEN, ":!stage15b/dev")
        if dirty:
            raise SystemExit("Commit before the final run:\n" + dirty)
        head = git("rev-parse", "HEAD")
    out = HERE / ("results" if mode == "final" else "dev")
    out.mkdir(exist_ok=mode != "final")
    work = tasks(seeds)
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
        picked = work[::max(1, len(work) // SAMPLED)][:SAMPLED]
        again = list(pool.map(run, picked, chunksize=1))
    first = {(r["family"], r["seed"], r["arm"]): r for r in rows}
    summary = summarize(rows, set(UNREACHABLE))
    summary["commit"] = head
    summary["checks"] = xv.checks(summary)
    summary["reproduced"] = all(r == first[r["family"], r["seed"], r["arm"]] for r in again)
    summary["acts_as_previous"] = same_behaviour(rows)
    stamp = 1
    while (out / f"{mode}-{stamp}.json").exists():
        stamp += 1
    (out / f"{mode}-{stamp}.json").write_text(json.dumps(dict(summary=summary, rows=rows)))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
