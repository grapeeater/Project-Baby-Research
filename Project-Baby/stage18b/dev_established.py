"""Development only: what can her established knowledge do by itself?

py -3.12 -m stage18b.dev_established [seeds] [first seed]

The same examination questions are answered by a frozen copy that holds only the established part of
every memory (nothing unverified), at the points where each schedule is examined and, for the
schedules that switch from birth, at their end.
"""
import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from itertools import product
from pathlib import Path

from stage18.run import ORDER, VISIT, probe, probe_scenes, scene_for, train
from stage18b.dev_protect import ALL, worlds_of
from stage18b.learner import Verified, fork
from stage18b.run import schedule

HERE = Path(__file__).resolve().parent


def established_only(learner):
    mine = copy(learner)
    mine.worlds = [fork(m) for m in learner.core]
    mine.searching, mine.confirmed = None, None
    return mine


def facts(held):
    return sum(len(m["relations"].yes) + len(m["relations"].no) + len(m["locking"].yes)
               + len(m["locking"].no) + sum(len(c.own) for c in m["contexts"]) for m in held)


def run(task):
    k, seed, kind = task
    made = worlds_of(k, seed)
    if made is None:
        return None
    worlds, labels = made
    if kind == "main":
        plan = [(w, VISIT, True) for w in ORDER[:4]]
    else:
        plan = schedule(kind)
    learner = Verified("baby")
    seen = [set() for _ in worlds]
    probes, out = {}, []
    for number, (w, count, look) in enumerate(plan):
        success = []
        for index in range(count):
            row = train(learner, worlds[w], scene_for(worlds[w], labels[w], seed,
                                                      f"{kind}{number}", index), seen[w])
            success.append(int(row["success"]))
        if w not in probes:
            probes[w] = probe_scenes(worlds[w], labels[w], seed, seen[w])
        if look or number == len(plan) - 1:
            alone = established_only(learner)
            out.append(dict(
                visit=number,
                established={v: probe(alone, worlds[v], probes[v])[0] for v in sorted(probes)},
                acted={v: probe(learner, worlds[v], probes[v])[0] for v in sorted(probes)},
                facts=facts(learner.core), held=facts(learner.worlds),
                sizes=[learner._verified(m) for m in learner.core]))
    return dict(set=k, seed=seed, kind=kind, out=out)


def main(argv):
    count = int(argv[0]) if argv else 2
    first = int(argv[1]) if len(argv) > 1 else 78001
    kinds = ("main", "protect", "twin", "cycle6", "cycle12")
    work = [(k, seed, kind) for kind, k, seed
            in product(kinds, range(len(ALL)), range(first, first + count))]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = [r for r in pool.map(run, work, chunksize=1) if r]
    stamp = 1
    while (HERE / "dev" / f"established-{stamp}.json.gz").exists():
        stamp += 1
    with gzip.open(HERE / "dev" / f"established-{stamp}.json.gz", "wt") as handle:
        json.dump(rows, handle)
    print("raw", f"dev/established-{stamp}.json.gz")
    for kind in kinds:
        mine = [r for r in rows if r["kind"] == kind]
        print(kind, len(mine), "lifetimes")
        for at in range(len(mine[0]["out"])):
            points = [r["out"][at] for r in mine]
            worlds = points[0]["established"]

            def share(key, w):
                return round(sum(p[key][w] for p in points) / len(points), 3)

            print(f"  after visit {points[0]['visit']}: established only",
                  {w: share("established", w) for w in worlds},
                  "| as she acts", {w: share("acted", w) for w in worlds},
                  f"| facts {sum(p['facts'] for p in points) / len(points):.0f}"
                  f" of {sum(p['held'] for p in points) / len(points):.0f}")


if __name__ == "__main__":
    main(sys.argv[1:])
