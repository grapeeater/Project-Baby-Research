"""Development only: whole lifetimes with lock worlds, as the registered run would be.
py -3.12 -m stage18.dev_locks [seeds] [first seed] [--no-locks]

Sets that eligibility would reject (two choice rules agreeing on half or more) are left out.
With --no-locks the same worlds, tasks and measures are used with the lock rules removed.
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations, product
from pathlib import Path

from stage17.devlocks import locked
from stage17.world import Lockless
from stage18.eligibility import AGREE, agreement
from stage18.measure import checks, summarize, transfer_original
from stage18.run import Transfer, ceiling, lifetime

HERE = Path(__file__).resolve().parent
SETS = (("alpha", "g1", "k1", "beta"), ("beta", "k3", "s2", "g7"), ("s1", "k4", "alpha", "k5"),
        ("g1", "s2", "k6", "alpha"), ("k1", "g8", "f6", "s1"), ("k3", "alpha", "g7", "k8"),
        ("s2", "k5", "beta", "g1"), ("k4", "f7", "k2", "s2"))
ARMS = ("new", "previous", "wiped", "truth")


def worlds_for(names, seed, lockless=False):
    made = [locked(n, 72001 + (seed % 2)) for n in names]
    if any(w is None for w in made):
        raise RuntimeError(f"No development lock rule for {names}")
    if lockless:
        made = [Lockless(w) for w in made]
    return made[:3] + [Transfer(made[0], made[3])]


def distinct(names, seed):
    made = [locked(n, 72001 + (seed % 2)) for n in names]
    return all(agreement(a, b) < AGREE for a, b in combinations(made, 2))


def run(task):
    names, seed, arm, lockless = task
    started = time.process_time()
    labels = list(names[:3]) + [f"{names[0]}+{names[3]}"]
    worlds = worlds_for(names, seed, lockless)
    out = ceiling(worlds, labels, seed) if arm == "truth" else lifetime(worlds, labels, seed, arm)
    # development keeps the measurements, not the action logs
    out.pop("curve_logs", None)
    out.pop("curve_training", None)
    out.pop("final", None)
    for visit in out.get("visits", []):
        for key in [k for k in visit if k.endswith("logs") or k.endswith("training")
                    or k.endswith("trace") and not k.startswith("false_working")]:
            del visit[key]
    out["seconds"] = time.process_time() - started
    return out


def report(rows):
    out = summarize(rows)
    for arm, entry in out.items():
        print(arm, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in entry.items()})
    if "new" in out and "transfer" in out:
        print({k: bool(v) for k, v in checks(out).items()})
        print("original transfer target met:", transfer_original(out["transfer"]))
    print("mean seconds per lifetime", round(sum(r["seconds"] for r in rows) / len(rows)))


def main(argv):
    lockless = "--no-locks" in argv
    argv = [a for a in argv if a != "--no-locks"]
    count = int(argv[0]) if argv else 1
    first = int(argv[1]) if len(argv) > 1 else 74001
    work = [(names, seed, arm, lockless)
            for names, seed, arm in product(SETS, range(first, first + count), ARMS)
            if distinct(names, seed)]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    kind = "nolocks" if lockless else "locks"
    stamp = 1
    while (HERE / "dev" / f"{kind}-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"{kind}-{stamp}.json").write_text(json.dumps(rows))
    print("raw", f"dev/{kind}-{stamp}.json")
    report(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
