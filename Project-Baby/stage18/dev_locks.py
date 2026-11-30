"""Development only: whole lifetimes with lock worlds, as the registered run would be.
py -3.12 -m stage18.dev_locks [seeds] [first seed]

Sets that eligibility would reject (two choice rules agreeing on half or more) are left out.
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations, product
from pathlib import Path

from stage17.devlocks import locked
from stage18.eligibility import AGREE, agreement
from stage18.measure import checks, summarize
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


def distinct(names, seed):
    made = [locked(n, 72001 + (seed % 2)) for n in names]
    return all(agreement(a, b) < AGREE for a, b in combinations(made, 2))


def run(task):
    names, seed, arm = task
    started = time.process_time()
    labels = list(names[:3]) + [f"{names[0]}+{names[3]}"]
    out = lifetime(worlds_for(names, seed), labels, seed, arm, curves=arm != "previous")
    from accounting import resident_bytes
    from stage12.learner import library_bytes
    from stage13.learner import term_bytes
    from stage18.forms import atom_bytes
    out["bytes"] = int(resident_bytes(out.pop("learner")) + library_bytes() + term_bytes()
                       + atom_bytes())
    for visit in out["visits"]:
        del visit["logs"]
    out["seconds"] = time.process_time() - started
    return out


def report(rows):
    out = summarize(rows)
    for arm, entry in out.items():
        print(arm, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in entry.items()})
    if "new" in out and "transfer" in out:
        print({k: bool(v) for k, v in checks(out).items()})
    mine = [r for r in rows if r["arm"] == "new"]
    print("return success by task position",
          [round(sum(r["visits"][3]["success"][i] for r in mine) / len(mine), 2) for i in range(12)])
    print("seconds per lifetime", round(sum(r["seconds"] for r in rows) / len(rows)))


def main(argv):
    count = int(argv[0]) if argv else 1
    first = int(argv[1]) if len(argv) > 1 else 74001
    work = [(names, seed, arm)
            for names, seed, arm in product(SETS, range(first, first + count), ARMS)
            if distinct(names, seed)]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    stamp = 1
    while (HERE / "dev" / f"locks-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"locks-{stamp}.json").write_text(json.dumps(rows))
    print("raw", f"dev/locks-{stamp}.json")
    report(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
