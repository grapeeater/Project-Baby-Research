"""Diagnose the twin-world contamination: branching vs Devin's routing candidate.

Twin schedule: A 90, twin 60 (A's choices, B's prerequisites and locks), A 60, twin 60, A 30.
The twin is indistinguishable from A by choices; only its locks/prerequisites differ.

Run:  py -3.12 -m stage18c.diagnose_twin [learner] [seed] [key...]

Reports, task by task, each memory's facts and how many are false for the world that memory
was most used in, plus which memory acted and what changed. Single process: development only.
"""
import sys
from itertools import product

from stage18.run import scene_for, train
from stage18.stress import Twin
from stage18b import study as xviiib
from stage18b.facts import facts_of, is_false
from stage18b.run import schedule
from stage18.run import Truth

SEEDS = (99001, 99002, 99003, 99004, 99005, 99006)


def make(name):
    if name == "branch":
        from stage18c.learner_branch import Branching
        return Branching("baby")
    if name == "switch":
        from stage18c.learner_switch import Switching
        return Switching("baby")
    if name == "candidate":
        from stage18c.learner_route import OpenTurnNoCleanHome
        return OpenTurnNoCleanHome("baby")
    raise SystemExit(name)


def run_twin(learner_name, key, seed):
    worlds, labels, twins, twin_labels = xviiib.four("sealed", list(key), seed)
    truths = [Truth(w) for w in twins]          # A, B, C, twin
    learner = make(learner_name)
    seen = [set() for _ in twins]
    owner = []                                  # world each memory was born in
    trace = []
    task_no = 0
    for number, (w, count, look) in enumerate(schedule("twin")):
        for index in range(count):
            scene = scene_for(twins[w], twin_labels[w], seed, f"twin{number}", index)
            train(learner, twins[w], scene, seen[w])
            while len(owner) < len(learner.worlds):
                owner.append(w)
            # false facts per memory, against the world it is most used in (owner)
            per_memory = []
            per_memory_best = []
            for i, core in enumerate(learner.core):
                false = [f for f in facts_of(core) if is_false(truths[owner[i]], f)]
                # also: false in EVERY world (the registered P6/P10 definition)
                false_any = [f for f in facts_of(core)
                             if all(is_false(t, f) for t in truths)]
                per_memory.append(len(false))
                per_memory_best.append(len(false_any))
            trace.append(dict(task=task_no, world=w, acting=learner.acted,
                              home=None if learner.searching else learner.home,
                              searching=bool(learner.searching),
                              memories=len(learner.worlds),
                              false=per_memory,
                              false_any=per_memory_best,
                              events=list(learner.events)))
            task_no += 1
    # final false counts per memory, against every world
    final = []
    for i, core in enumerate(learner.core):
        counts = [sum(is_false(t, f) for f in facts_of(core)) for t in truths]
        final.append(dict(owner=owner[i] if i < len(owner) else None,
                          false_per_world=counts,
                          facts=len(facts_of(core)),
                          best=min(counts)))
    return dict(learner=learner_name, key=list(key), seed=seed,
                false_ever=max(max(t["false"]) for t in trace),
                false_lifetimes=[t for t in trace if sum(t["false"]) > 0],
                final=final, events={e: learner.events.count(e) for e in set(learner.events)},
                memories=len(learner.worlds), owners=owner, trace=trace)


def scan(learner_name, key=None, seeds=SEEDS):
    keys = [list(key)] if key else [list(k) for k in
        (["q1", "q3", "q5", "q7"], ["q3", "q5", "q7", "q8"], ["q5", "q7", "q8", "q9"],
         ["q7", "q8", "q9", "q10"], ["q8", "q9", "q10", "q11"], ["q9", "q10", "q11", "q12"],
         ["q10", "q11", "q12", "q1"], ["q11", "q12", "q1", "q3"], ["q12", "q1", "q3", "q5"])]
    out = []
    for key, seed in product(keys, seeds):
        r = run_twin(learner_name, key, seed)
        out.append(r)
        flag = "FALSE" if r["false_ever"] else "ok"
        print(f"{learner_name:10s} {''.join(key):20s} seed {seed}: {flag} "
              f"false_ever={r['false_ever']} memories={r['memories']} events={r['events']}",
              flush=True)
    return out


def main(argv):
    learner = argv[0] if argv else "candidate"
    if len(argv) >= 2 and argv[1] == "scan":
        key = argv[2] if len(argv) > 2 else None
        scan(learner, key)
        return
    seed = int(argv[1]) if len(argv) > 1 else 99001
    key = list(argv[2]) if len(argv) > 2 else ["q7", "q8", "q9", "q10"]
    r = run_twin(learner, key, seed)
    print(f"learner={learner} key={key} seed={seed} false_ever={r['false_ever']}")
    print(f"events={r['events']} memories={r['memories']} owners={r['owners']}")
    for i, f in enumerate(r["final"]):
        print(f"  memory {i}: owner={f['owner']} facts={f['facts']} "
              f"false_per_world[A,B,C,twin]={f['false_per_world']}")
    # print the first false task and its neighbourhood
    for t in r["trace"]:
        if sum(t["false"]) > 0:
            print(f"  FIRST FALSE at task {t['task']} world {t['world']} acting {t['acting']} "
                  f"home {t['home']} searching {t['searching']} false={t['false']} "
                  f"events={t['events'][-6:]}")
            break


if __name__ == "__main__":
    main(sys.argv[1:])
