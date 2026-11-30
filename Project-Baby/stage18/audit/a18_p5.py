"""P5 counted action by action. The registered count gives every action of a task to the memory in
use when the task ended. Here the memory in use is noted when each action is chosen.

py -3.12 stage18/audit/a18_p5.py <seeds per set> <workers>     writes out_p5.txt
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

from a18_common import HERE, drive, scene_for, worlds_for

SETS = [("p5", "p6", "p7", "p8"), ("p6", "p7", "p8", "p5"), ("p7", "p8", "p5", "p6"), ("p8", "p5", "p6", "p7")]


def run(task):
    names, seed = task
    from stage18.learner import Persisting
    worlds, labels = worlds_for(names, seed)
    lr = Persisting("baby")
    used_now = []
    plain = lr.choose

    def choose(dials, locked=frozenset()):
        act = plain(dials, locked)
        if act is not None:
            used_now.append(lr.acting)
        return act

    lr.choose = choose
    owner, rows = {}, []
    for v, w in enumerate((0, 1, 2, 0, 3)):
        stayed = {}
        for i in range(120):
            del used_now[:]
            sc = scene_for(worlds[w], labels[w], seed, v, i)
            level = lr.level(sc)
            row = drive(lr, worlds[w], sc, False, 80)
            lr.finish(level, row["solved"], len(sc.targets))
            end = lr.acting
            if end is not None:
                stayed[end] = stayed.get(end, 0) + 1
            rows.append((v, w, i, list(used_now), end))
        for used, n in stayed.items():
            if used not in owner and n > 60:
                owner[used] = w
    reg = act = per_action = scratch = unowned = 0
    for v, w, i, used, end in rows:
        if i < 5:
            continue
        act += len(used)
        if end is not None:
            reg += len(used) * (owner.get(end, w) != w)
        for u in used:
            if u is None:
                scratch += 1
            elif u not in owner:
                unowned += 1
            else:
                per_action += owner[u] != w
    return dict(task=[list(names), seed], actions=act, registered=reg, per_action=per_action, scratch=scratch, unowned=unowned)


if __name__ == "__main__":
    n, workers = int(sys.argv[1]), int(sys.argv[2])
    work = [(s, seed) for s in SETS for seed in range(98001, 98001 + n)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        outs = list(pool.map(run, work, chunksize=1))
    json.dump(outs, open(HERE / "out_p5.json", "w"))
    t = {k: sum(o[k] for o in outs) for k in ("actions", "registered", "per_action", "scratch", "unowned")}
    text = (f"{len(outs)} lifetimes, actions after each visit's first 5 tasks: {t['actions']}\n"
            f"  counted by the memory in use at the end of the task (as registered, owners as finally claimed): {t['registered']} ({t['registered'] / t['actions']:.4%})\n"
            f"  counted action by action, from a memory another world owns: {t['per_action']} ({t['per_action'] / t['actions']:.4%})\n"
            f"  actions taken from unfinished notes: {t['scratch']} ({t['scratch'] / t['actions']:.4%}); from a memory no world claimed: {t['unowned']}\n")
    print(text)
    open(HERE / "out_p5.txt", "w").write(text)
