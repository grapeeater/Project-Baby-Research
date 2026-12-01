"""Auditor's trace of Stage XVI's `alternate` lifetime (used worlds): at each swap of the law, what
state she is in before the first affected task and what happens in it. One process.

py -3.12 stage18c/audit/d_trace.py <arm> <first seed> <seeds>      arm: b, branch, switch
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from stage11.env import MAX_ACTIONS  # noqa: E402
from stage12 import study as xii  # noqa: E402
from stage18.learner import MATURE  # noqa: E402
from stage18b.dev_preserve import WORLDS, family  # noqa: E402
from stage18c.dev_branch import make  # noqa: E402


def life(name, seed, arm):
    rules = family(name, seed)
    lr = make(arm)
    out = []
    waiting = None
    for index in range(180):
        if index in xii.SWITCHES:
            waiting = index
        scene = xii.training_scene(rules, name, seed, index)
        changed = xii.changed_at("alternate", index)
        hit = waiting is not None and xii.affected(rules, scene)
        if hit:
            n_aff = sum(rules.right(False, s, t) != rules.right(True, s, t)
                        for t in xii.needed_set(rules, scene) for s in (0, 1))
            before = dict(swap=waiting, at=index, to="changed" if changed else "first", memories=len(lr.worlds),
                          home=lr.home, searching=lr.searching is not None,
                          home_mature=lr._verified(lr.worlds[lr.home]) >= MATURE,
                          verified=[lr._verified(w) for w in lr.worlds], differ=n_aff, events=len(lr.events))
        level = lr.level(scene)
        row = xii.run_episode(lr, rules, scene, changed, MAX_ACTIONS)
        if hit:
            before.update(success=bool(row["success"]), wasted=len(row["log"]) - row["shortest"], acted=lr.acting,
                          fit=[round(v, 2) for v in lr.fit], broken=list(lr.broken))
        lr.finish(level, row["solved"], len(scene.targets))
        if hit:
            before.update(home_after=lr.home, searching_after=lr.searching is not None, new_events=lr.events[before["events"]:])
            out.append(before)
            waiting = None
    return dict(family=name, seed=seed, arm=arm, swaps=out, memories=len(lr.worlds),
                events={e: lr.events.count(e) for e in set(lr.events)})


if __name__ == "__main__":
    arm, first, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    with open(HERE / f"out_d_trace_{arm}.jsonl", "a") as keep:
        for seed in range(first, first + n):
            for name in WORLDS:
                keep.write(json.dumps(life(name, seed, arm)) + chr(10))
                keep.flush()
