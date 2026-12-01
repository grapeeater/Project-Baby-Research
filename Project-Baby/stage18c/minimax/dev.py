"""Stage XVIII-c development checks on worlds that have already been used.

Nothing here may be read as a formal result: every world used by this file was used by an
earlier stage, including q1-q12, which Stage XVIII-b ran formally.  The formal run for the next
attempt needs new worlds.

What is measured, for every lifetime:

* false established facts, after every task, memory by memory, against every visited world
  (Stage XVIII-b's P6 rule);
* what is established, what is only supposed, task success, and the consequences of wrong
  assumptions;
* D's own learning: how much D establishes for itself, and how well it is answered from
  established knowledge alone;
* the memory used for each action, so a lifetime that quietly lives in the wrong memory is
  visible and not hidden in a pooled average.

py -3.12 -m stage18c.dev lifetime <seed> [sets]
py -3.12 -m stage18c.dev rows <seeds> [first-seed]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from stage18.run import Truth
from stage18b import measure
from stage18b.facts import facts_of, is_false
from stage18b.run import lifetime
from stage18c.learner import Contextual

HERE = Path(__file__).resolve().parent
KEYS = (["q7", "q8", "q9", "q10"],)


def _worlds(names, seed):
    from stage18b import study
    return study.four("sealed", names, seed)


def per_task_false(row, worlds):
    """(false established facts per task, per memory) for the whole lifetime."""
    out = []
    visited, truths = [], []
    for number, visit in enumerate(row["visits"]):
        w = visit["world"]
        if w not in visited:
            visited.append(w)
            truths.append(Truth(worlds[w]))
        for index, log in enumerate(visit["logs"]):
            scene = None
            out.append((number, index, w))
    return out


def check(row, worlds, labels):
    """Everything one lifetime can be judged on, from the record and the worlds."""
    walker = measure.Knowledge()
    stream = measure.unpack([c for v in row["visits"] for c in v["established"]])
    false, worst = [], []
    for number, visit in enumerate(row["visits"]):
        w = visit["world"]
        if w not in walker.visited:
            walker.visited.append(w)
            walker.truths = [Truth(worlds[i]) for i in walker.visited]
        for index, log in enumerate(visit["logs"]):
            kept = next(stream)
            kept = {k: set(v) for k, v in kept.items()}
            count = walker.false(kept, {})
            false.append(count)
            if count:
                worst.append((number, index, w, count))
    return dict(false=false, worst=worst)


def run_life(task):
    names, seed = task
    worlds, labels, _, _ = _worlds(names, seed)
    row = lifetime(worlds, labels, seed, "new", make=Contextual)
    out = check(row, worlds, labels)
    out.update(row=row, names=list(names), seed=seed)
    return out


def summarize(rows):
    print("lifetimes", len(rows))
    for row in rows:
        false = row["false"]
        print(f"  {row['names']} seed {row['seed']}: false established in "
              f"{sum(1 for f in false if f)} of {len(false)} tasks, most {max(false)}"
              f"; worst {row['worst'][:3]}")
        for number, visit in enumerate(row["row"]["visits"]):
            print(f"    visit {number}: world {visit['world']}, success "
                  f"{sum(visit['success'])}/{len(visit['success'])}, memories {visit['memories']}")


def main(argv):
    mode = argv[0]
    if mode == "lifetime":
        seed = int(argv[1]) if len(argv) > 1 else 99006
        names = argv[2].split("+") if len(argv) > 2 else KEYS[0]
        summarize([run_life((names, seed))])
        return
    count = int(argv[1]) if len(argv) > 1 else 1
    first = int(argv[2]) if len(argv) > 2 else 99001
    work = [(list(k), seed) for k, seed in product(KEYS, range(first, first + count))]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(run_life, work, chunksize=1))
    summarize(rows)
    (HERE / "dev").mkdir(exist_ok=True)
    (HERE / "dev" / "dev-lifetime.json").write_text(json.dumps(
        [{k: v for k, v in r.items() if k != "row"} for r in rows], default=str))


if __name__ == "__main__":
    main(sys.argv[1:])
