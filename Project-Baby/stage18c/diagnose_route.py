"""Reproduce the memory-routing gap Fable diagnosed, on one used Stage XVI lifetime.

py -3.12 -m stage18c.diagnose_route

Writes `dev/diagnose-route.json`.  The task is the first affected task after the 160-task law
swap in alpha, seed 72001.  In the unchanged branching learner it is solved from memory 0 while
the settled home is memory 1; the task is neither added nor supposed anywhere.  This is a
development diagnostic, not a formal result.
"""
import json
import sys
from pathlib import Path

from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage18b.dev_preserve import family
from stage18c.dev_route import make

HERE = Path(__file__).resolve().parent


def answers(memory, key):
    return sorted(c.own[key] for c in memory["contexts"]
                  if key in c.own and not c.own[key] & (c.own[key] - 1))


def run(arm, swap=160):
    rules = family("alpha", 72001)
    learner = make(arm)
    added = []
    original = learner._add

    def recording_add(index, task, learned=None):
        kind = original(index, task, learned)
        added.append(dict(index=index, kind=kind, actions=len(task[1])))
        return kind

    learner._add = recording_add
    waiting = None
    for index in range(180):
        if index in xii.SWITCHES:
            waiting = index
        scene = xii.training_scene(rules, "alpha", 72001, index)
        changed = xii.changed_at("alternate", index)
        hit = waiting == swap and xii.affected(rules, scene)
        level = learner.level(scene)
        row = xii.run_episode(learner, rules, scene, changed, MAX_ACTIONS)
        if hit:
            before = dict(task=index, home=learner.home, memories=len(learner.worlds),
                          pending=[len(p) for p in learner.pend])
            shown = [((e[1][e[2][0]], scene.targets[e[2][0]]), e[2][1])
                     for e in learner.log if e[0] == "act" and e[3]]
            acted = learner.acting
            fit = list(learner.fit)
            pre_missing = [repr(key) for key, choice in shown
                           if 1 << choice not in answers(learner.worlds[acted], key)]
            added_before = list(added)
        learner.finish(level, row["solved"], len(scene.targets))
        if hit:
            post_missing = [repr(key) for key, choice in shown
                            if 1 << choice not in answers(learner.worlds[acted], key)]
            return dict(arm=arm, before=before, success=bool(row["success"]), acted=acted,
                        fit=[round(v, 3) for v in fit], home_after=learner.home,
                        successful_keys=len(shown), missing_before=pre_missing,
                        missing_after=post_missing,
                        added_during_finish=added[len(added_before):],
                        pending_after=[len(p) for p in learner.pend],
                        events=learner.events[-6:])
    raise RuntimeError("the requested swap had no affected task")


def main():
    rows = [run("branch"), run("follow")]
    out = HERE / "dev" / "diagnose-route.json"
    out.write_text(json.dumps(rows, indent=1) + chr(10))
    print(json.dumps(rows, indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main()
