"""Development only: whole lifetimes with lock worlds, as the registered run would be.
py -3.12 -m stage18.dev_locks [seeds] [first seed]"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from stage17.devlocks import locked
from stage18.measure import summarize
from stage18.run import Transfer, lifetime

HERE = Path(__file__).resolve().parent
SETS = (("alpha", "g1", "k1", "beta"), ("beta", "k3", "s2", "g7"), ("s1", "k4", "alpha", "k5"),
        ("g1", "s2", "k6", "alpha"), ("k1", "g8", "f6", "s1"), ("k3", "alpha", "g7", "k8"),
        ("s2", "k5", "beta", "g1"), ("k4", "f7", "k2", "s2"))
ARMS = ("new", "previous", "wiped")


def worlds_for(names, seed):
    made = [locked(n, 72001 + (seed % 2)) for n in names]
    if any(w is None for w in made):
        raise RuntimeError(f"No development lock rule for {names}")
    return made[:3] + [Transfer(made[0], made[3])]


def run(task):
    names, seed, arm = task
    labels = list(names[:3]) + [f"{names[0]}+{names[3]}"]
    out = lifetime(worlds_for(names, seed), labels, seed, arm, curves=arm != "previous")
    from accounting import resident_bytes
    from stage12.learner import library_bytes
    from stage13.learner import term_bytes
    out["bytes"] = int(resident_bytes(out.pop("learner")) + library_bytes() + term_bytes())
    for visit in out["visits"]:
        del visit["logs"]
    return out


def main(argv):
    count = int(argv[0]) if argv else 1
    first = int(argv[1]) if len(argv) > 1 else 74001
    work = list(product(SETS, range(first, first + count), ARMS))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    stamp = 1
    while (HERE / "dev" / f"locks-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"locks-{stamp}.json").write_text(json.dumps(rows))
    print(json.dumps(summarize(rows), indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
