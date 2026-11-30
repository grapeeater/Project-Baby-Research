"""Development only: where do facts filed under the wrong world go? (stress.py has the method.)

py -3.12 -m stage18.dev_misfile [seeds]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from stage18.dev_locks import SETS, distinct, worlds_for
from stage18.stress import SCHEDULES, misfiling, misfiling_summary

HERE = Path(__file__).resolve().parent


def run(task):
    k, seed, kind = task
    names = SETS[k]
    labels = list(names[:3]) + [f"{names[0]}+{names[3]}"]
    return dict(misfiling(worlds_for(names, seed), labels, seed, kind), set=k)


def main(argv):
    count = int(argv[0]) if argv else 2
    work = [(k, seed, kind) for k, seed, kind
            in product(range(len(SETS)), range(74001, 74001 + count), SCHEDULES)
            if distinct(SETS[k], seed)]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    stamp = 1
    while (HERE / "dev" / f"misfile-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"misfile-{stamp}.json").write_text(json.dumps(rows))
    print("raw", f"dev/misfile-{stamp}.json")
    print(json.dumps(misfiling_summary(rows), indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
