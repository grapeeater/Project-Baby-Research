"""Stage XVI alternate (old-law-return) for the fix candidates, alternate condition only.

Run:  py -3.12 -m stage18c.xvi_quick [seeds] [learners]
"""
import sys
from stage18c.learner_route import OpenTurnNoCleanHome


class NoAdoptKin(OpenTurnNoCleanHome):
    ADOPT_KIN = False


class NoFollowSilent(OpenTurnNoCleanHome):
    FOLLOW_SILENT = False


def make(name):
    return dict(candidate=OpenTurnNoCleanHome, noadoptkin=NoAdoptKin,
                nofollowsilent=NoFollowSilent, branch=None)[name]("baby")


def run(name, seed):
    from stage11.env import MAX_ACTIONS
    from stage12 import study as xii
    from stage16.measure import LENGTH, summarize
    from stage17.explore import family
    from stage18b.dev_preserve import WORLDS
    rows = []
    for wname in WORLDS:
        rules = family(wname, seed)
        learner = make(name)
        episodes = []
        for index in range(LENGTH):
            scene = xii.training_scene(rules, wname, seed, index)
            level = learner.level(scene)
            row = xii.run_episode(learner, rules, scene, xii.changed_at("alternate", index), MAX_ACTIONS)
            learner.finish(level, row["solved"], len(scene.targets))
            episodes.append((bool(row["affected"]), bool(row["success"]), len(row["log"])))
        rows.append(dict(family=wname, condition="alternate", seed=seed, arm=name,
                         episodes=episodes, probes=[], false_rules=0, false_facts=0,
                         memories=len(learner.worlds)))
    return summarize(rows)


def main(argv):
    seeds = [int(x) for x in argv[0].split(",")] if argv and argv[0][0].isdigit() else [72001, 72004, 72005]
    learners = argv[1].split(",") if len(argv) > 1 else ["candidate", "noadoptkin", "nofollowsilent"]
    for name in learners:
        per_seed = []
        for seed in seeds:
            out = run(name, seed)
            per_seed.append(out["on_return"])
            print(f"{name:16s} seed {seed}: on_return={out['on_return']:.3f} "
                  f"false={out['false_knowledge']}", flush=True)
        print(f"{name:16s} POOLED on_return = {sum(per_seed)/len(per_seed):.3f} "
              f"over {len(per_seed)} seeds", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
