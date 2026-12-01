"""Auditor: action by action, the first affected task after one swap. py -3.12 d_one.py <arm> <world> <seed> <swap> [more swaps]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage18b.dev_preserve import family
from stage18c.dev_branch import make

arm, name, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
swaps = [int(x) for x in sys.argv[4:]]
rules, lr = family(name, seed), make(arm)
waiting = None
for index in range(180):
    if index in xii.SWITCHES:
        waiting = index
    scene = xii.training_scene(rules, name, seed, index)
    changed = xii.changed_at("alternate", index)
    show = waiting in swaps and xii.affected(rules, scene)
    if show:
        waiting = None
        print(f"\n{arm} {name} {seed} task {index} law {'changed' if changed else 'first'} home {lr.home} memories {len(lr.worlds)}")
        for i, t in enumerate(scene.targets):
            print("  target", i, t, "first law", [rules.right(False, s, t) for s in (0, 1)], "changed", [rules.right(True, s, t) for s in (0, 1)],
                  "requires", [j for j, o in enumerate(scene.targets) if j != i and rules.requires(t, o)] if hasattr(rules, "requires") else "")
        print("  goals", scene.goals)
        choose, observe = lr.choose, lr.observe
        def c(dials, *a, _c=choose):
            act = _c(dials, *a)
            print("   dials", dials, "acting", lr.acting, "current", lr.current, "challenge", lr.challenge, "->", act, end=" ")
            return act
        def o(before, action, advanced, _o=observe):
            _o(before, action, advanced)
            print("ok" if advanced else "FAIL", "fit", [round(v, 2) for v in lr.fit], "broken", lr.broken, "acting", lr.acting)
        lr.choose, lr.observe = c, o
    level = lr.level(scene)
    row = xii.run_episode(lr, rules, scene, changed, MAX_ACTIONS)
    if show:
        del lr.choose, lr.observe
        print("  success", row["success"], "actions", len(row["log"]), "shortest", row["shortest"])
    lr.finish(level, row["solved"], len(scene.targets))
