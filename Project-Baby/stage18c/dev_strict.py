"""Development only: a stricter reading of contamination than the registered P6 measure.

P6 counts a stored fact false only when no visited world accounts for it, memory by memory. That is
the registered rule and it is not changed here. But it lets a memory that belongs to one world hold
another world's law and still be counted as explained, so long as that other world was visited.

This script asks the stricter question: does any memory hold, as established knowledge, a fact that
is false for the world that memory is mostly used in? It reads a saved record and the worlds; no
learner runs, nothing is judged.

py -3.12 -m stage18c.dev_strict <dir>
"""
import sys
from pathlib import Path

from stage18b import study
from stage18b.facts import Truth, is_false, unpack


def memory_worlds(row):
    """{memory serial: the world it was most often acted from in}"""
    used = {}
    for visit in row["visits"]:
        for name in visit["acted"]:
            if name is not None:
                used.setdefault(name, {}).setdefault(visit["world"], 0)
                used[name][visit["world"]] += 1
    return {name: max(counts, key=lambda w: (counts[w], -w)) for name, counts in used.items()}


def one(row):
    worlds, labels, _, _ = study.four(row["source"], row["key"], row["seed"])
    truths = [Truth(w) for w in worlds]
    owner = memory_worlds(row)
    changes = unpack([c for v in row["visits"] for c in v["established"]])
    bad_tasks, worst, where = 0, 0, None
    for number, visit in enumerate(row["visits"]):
        for index in range(len(visit["logs"])):
            kept = next(changes)
            bad = 0
            for name, facts in kept.items():
                world = owner.get(int(name))
                if world is None:
                    continue
                bad += sum(is_false(truths[world], f) for f in facts)
            if bad:
                bad_tasks += 1
                if bad > worst:
                    worst, where = bad, f"visit {number}, task {index}, world {visit['world']}"
    return dict(sets=row["sets"], seed=row["seed"], memories=len(owner), bad_tasks=bad_tasks,
                worst=worst, where=where)


def main(argv):
    directory = Path(argv[0])
    record = study.load(directory)
    rows = [r for r in record["rows"] if r["arm"] == "new"]
    out = [one(r) for r in rows]
    print(f"learner {record.get('learner', '?')}: {len(out)} lifetimes")
    print(f"lifetimes where a memory held a fact false for its own world:"
          f" {sum(r['bad_tasks'] > 0 for r in out)} of {len(out)}")
    print(f"tasks with such a fact: {sum(r['bad_tasks'] for r in out)}; most in one task:"
          f" {max(r['worst'] for r in out)}")
    for row in out:
        if row["bad_tasks"]:
            print(f"   {('-'.join(row['sets']))} seed {row['seed']}: {row['bad_tasks']} tasks,"
                  f" first at {row['where']}")
    print("memories per lifetime: " + ", ".join(str(sorted({r['memories'] for r in out}))))


if __name__ == "__main__":
    main(sys.argv[1:])
