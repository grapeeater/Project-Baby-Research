"""Development runs on used worlds only. py -3.12 -m stage17.develop [seeds] [worlds...]"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path

from stage17 import measure
from stage17.devlocks import locked
from stage17.explore import WORLDS

HERE = Path(__file__).resolve().parent


def main(first, count, worlds):
    started = time.time()
    work = list(product(worlds, range(first, first + count), measure.ARMS))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = [row for batch in pool.map(partial(measure.run, rules_for=locked), work,
                                          chunksize=1) for row in batch]
    stamp = 1
    while (HERE / "dev" / f"develop-{stamp}.json").exists():
        stamp += 1
    summary = dict(first_seed=first, seeds=count, worlds=list(worlds),
                   **measure.summarize(rows, list(worlds)))
    (HERE / "dev" / f"develop-{stamp}.json").write_text(json.dumps(dict(summary=summary,
                                                                      rows=rows)))
    for arm, entry in summary.items():
        if isinstance(entry, dict):
            print(arm, {k: (round(v, 3) if isinstance(v, float) else v)
                        for k, v in entry.items() if not k.endswith("_by_world")})
            print("    long by world", {k: round(v, 2) for k, v in entry["long_by_world"].items()
                                        if v is not None})
    mine = [r for r in rows if r["arm"] == "new"]
    print("false rules/facts/locks", sum(r["false_rules"] + r["false_facts"] + r["false_locks"]
                                          for r in rows),
          "| locks known", measure.mean(r["locks_known"] for r in mine),
          "| unfinished training per arm",
          {a: measure.mean(r["unfinished_training"] for r in rows if r["arm"] == a)
           for a in measure.ARMS},
          "| peak bytes", max(r["bytes"] for r in mine),
          "| seconds", round(time.time() - started), "| saved as", stamp)


if __name__ == "__main__":
    args = sys.argv[1:]
    main(int(args[0]) if args else 72001, int(args[1]) if len(args) > 1 else 1,
         tuple(args[2:]) or WORLDS)
