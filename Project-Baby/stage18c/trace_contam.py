"""Detailed trace of the twin contamination: what gets established, where, and why it is false.

Run:  py -3.12 -m stage18c.trace_contam <key> <seed> [learner]

Prints, at the first task where a false fact enters a memory's established part:
  - the classification of the task against every memory
  - the facts newly established and which are false, and for which world
  - the memory state and the events around it
"""
import sys

from stage18.run import scene_for, train, Truth
from stage18b import study as xviiib
from stage18b.facts import facts_of, is_false
from stage18b.run import schedule


def make(name):
    if name == "branch":
        from stage18c.learner_branch import Branching
        return Branching("baby")
    if name == "candidate":
        from stage18c.learner_route import OpenTurnNoCleanHome
        return OpenTurnNoCleanHome("baby")
    if name == "switch":
        from stage18c.learner_switch import Switching
        return Switching("baby")
    if name == "guard":
        from stage18c.learner_guard import Guarded
        return Guarded("baby")
    raise SystemExit(name)


def main(argv):
    if len(argv) >= 2 and argv[0].startswith("q"):
        # q9,q10,q11,q12 99003 candidate
        key = argv[0].split(",")
        seed = int(argv[1])
        learner_name = argv[2] if len(argv) > 2 else "candidate"
    else:
        key = argv[0].split(",") if len(argv) > 0 else ["q9", "q10", "q11", "q12"]
        seed = int(argv[1]) if len(argv) > 1 else 99003
        learner_name = argv[2] if len(argv) > 2 else "candidate"

    worlds, labels, twins, twin_labels = xviiib.four("sealed", key, seed)
    truths = [Truth(w) for w in twins]          # A, B, C, twin
    learner = make(learner_name)
    seen = [set() for _ in twins]
    owner = []
    prev_facts = None
    task_no = 0
    printed = 0
    for number, (w, count, look) in enumerate(schedule("twin")):
        for index in range(count):
            scene = scene_for(twins[w], twin_labels[w], seed, f"twin{number}", index)
            train(learner, twins[w], scene, seen[w])
            while len(owner) < len(learner.worlds):
                owner.append(w)
            # diff each core
            core_facts = [facts_of(c) for c in learner.core]
            if prev_facts is not None and printed < 6:
                for i, facts in enumerate(core_facts):
                    added = facts - prev_facts[i] if i < len(prev_facts) else facts
                    false_owner = [f for f in added if is_false(truths[owner[i]], f)]
                    false_any = [f for f in added if all(is_false(t, f) for t in truths)]
                    if false_owner or false_any:
                        print(f"\n=== task {task_no} world {w} (visit {number}) "
                              f"learner={learner_name} ===")
                        print(f"  home={learner.home} searching={bool(learner.searching)} "
                              f"acting={learner.acted} memories={len(learner.worlds)}")
                        print(f"  owners={owner}")
                        print(f"  events(last 12)={learner.events[-12:]}")
                        print(f"  memory {i} added {len(added)} facts; "
                              f"false-for-owner {len(false_owner)}, false-for-all {len(false_any)}")
                        for f in false_any[:12]:
                            print(f"    FALSE(any): {f}")
                        for f in false_owner[:12]:
                            print(f"    FALSE(owner w{owner[i]}): {f} "
                                  f"-> in A? {not is_false(truths[0], f)} "
                                  f"in twin? {not is_false(truths[3], f)}")
                        printed += 1
            prev_facts = core_facts
            task_no += 1
    # final summary: each memory's facts and false counts per world
    print(f"\n=== FINAL learner={learner_name} key={key} seed={seed} ===")
    print(f"memories={len(learner.worlds)} owners={owner} events="
          f"{ {e: learner.events.count(e) for e in set(learner.events)} }")
    for i, core in enumerate(learner.core):
        counts = [sum(is_false(t, f) for f in facts_of(core)) for t in truths]
        print(f"  memory {i} (owner w{owner[i]}): facts={len(facts_of(core))} "
              f"false_per[A,B,C,twin]={counts}")


if __name__ == "__main__":
    main(sys.argv[1:])
