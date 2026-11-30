"""Development only: where do facts filed under the wrong world go?

py -3.12 -m stage18.dev_misfile [seeds]

The learner is never told the world. This script is: each memory is assigned the world she was in
when it was created, and after every learning task every memory is checked against that world's
true rules. "kept" is every memory she is not in plus the confirmed state of the one she is in;
"working" is her notes for the memory in use and any search.

Schedules:
  plain     the registered order A B C A D, 120 tasks a visit
  short     A B C A B C ..., 12 tasks a visit
  flicker   A B A B ..., 3 tasks a visit, after 60 tasks in A and 60 in B
  twin      A, then a world with A's choices but B's prerequisites and locks, and back
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from stage18.dev_locks import SETS, distinct, worlds_for
from stage18.learner import Persisting
from stage18.run import Truth, false_in, scene_for, train

HERE = Path(__file__).resolve().parent


class Twin:
    def __init__(self, a, b):
        self.right, self.requires, self.locks = a.right, b.requires, b.locks


def schedule(kind, worlds):
    """(world index, tasks) pairs."""
    if kind == "plain":
        return [(w, 120) for w in (0, 1, 2, 0, 3)]
    if kind == "short":
        return [(w, 12) for _ in range(8) for w in (0, 1, 2)]
    if kind == "flicker":
        return [(0, 60), (1, 60)] + [(w, 3) for _ in range(20) for w in (0, 1)] + [(0, 60), (1, 60)]
    return [(0, 90), (4, 60), (0, 60), (4, 60)]


def run(task):
    k, seed, kind = task
    names = SETS[k]
    worlds = worlds_for(names, seed)
    worlds.append(Twin(worlds[0], worlds[1]))
    labels = list(names[:3]) + [f"{names[0]}+{names[3]}", f"{names[0]}|{names[1]}"]
    truths = [Truth(rules) for rules in worlds]
    learner = Persisting("baby")
    owner = [None]
    seen = [set() for _ in worlds]
    kept_trace, working_trace = [], []
    for visit, (w, count) in enumerate(schedule(kind, worlds)):
        for index in range(count):
            held = len(learner.worlds), learner.events.count("forgot")
            train(learner, worlds[w], scene_for(worlds[w], labels[w], seed, f"{kind}{visit}", index),
                  seen[w])
            if owner[0] is None:
                owner[0] = w
            if learner.events.count("forgot") != held[1]:
                raise RuntimeError("a memory was dropped; owners can no longer be followed")
            while len(owner) < len(learner.worlds):
                owner.append(w)
            kept = []
            for i, memory in enumerate(learner.worlds):
                if not learner.searching and i == learner.home:
                    memory = learner.confirmed
                    if memory is None:
                        continue
                kept.append(false_in(truths[owner[i]], memory))
            kept_trace.append(sum(kept))
            notes = []
            if learner.searching:
                search = learner.searching
                notes.append(min(false_in(t, search["scratch"]) for t in truths))
                notes.append(false_in(truths[owner[search["left"][0]]], search["left"][1]))
            else:
                notes.append(false_in(truths[owner[learner.home]], learner.worlds[learner.home]))
            working_trace.append(sum(notes))

    def longest(trace):
        best = run_ = 0
        for value in trace:
            run_ = run_ + 1 if value else 0
            best = max(best, run_)
        return best

    final = [false_in(truths[owner[i]], memory) for i, memory in enumerate(learner.worlds)]
    mixed = [min(false_in(t, memory) for t in truths) for memory in learner.worlds]
    return dict(set=k, seed=seed, kind=kind, tasks=len(kept_trace), memories=len(learner.worlds),
                owners=owner, final_false=final, final_unaccountable=mixed,
                kept_peak=max(kept_trace), kept_longest=longest(kept_trace),
                kept_end=kept_trace[-1], working_peak=max(working_trace),
                working_longest=longest(working_trace))


def main(argv):
    count = int(argv[0]) if argv else 2
    kinds = ("plain", "short", "flicker", "twin")
    work = [(k, seed, kind) for k, seed, kind
            in product(range(len(SETS)), range(74001, 74001 + count), kinds)
            if distinct(SETS[k], seed)]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    stamp = 1
    while (HERE / "dev" / f"misfile-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"misfile-{stamp}.json").write_text(json.dumps(rows))
    print("raw", f"dev/misfile-{stamp}.json")
    for kind in kinds:
        mine = [r for r in rows if r["kind"] == kind]
        print(f"{kind:8} lifetimes {len(mine)}"
              f" | kept: peak {max(r['kept_peak'] for r in mine)}"
              f" longest run {max(r['kept_longest'] for r in mine)}"
              f" lifetimes ending with any {sum(r['kept_end'] > 0 for r in mine)}"
              f" | any memory false for its own world at end {sum(sum(r['final_false']) > 0 for r in mine)}"
              f" (explained by no visited world {sum(sum(r['final_unaccountable']) > 0 for r in mine)})"
              f" | working: peak {max(r['working_peak'] for r in mine)}"
              f" longest run {max(r['working_longest'] for r in mine)}"
              f" | memories {sorted(r['memories'] for r in mine)}")


if __name__ == "__main__":
    main(sys.argv[1:])
