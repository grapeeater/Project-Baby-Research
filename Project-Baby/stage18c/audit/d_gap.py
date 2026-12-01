"""Auditor: at each swap's first affected task, does the memory holding the returning law have a
rule for every choice the task needs that differs between the laws? Counts over lifetimes.
py -3.12 d_gap.py <arm> <first seed> <seeds>"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage18b.dev_preserve import WORLDS, family
from stage18c.dev_branch import make

def single(memory, key, right):
    """some law in this memory has settled this key on the right choice"""
    return any(c.own.get(key, 0) == 1 << right for c in memory["contexts"])

arm, first, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
out = []
for seed in range(first, first + n):
    for name in WORLDS:
        rules, lr, waiting = family(name, seed), make(arm), None
        learned_elsewhere = 0
        for index in range(180):
            if index in xii.SWITCHES:
                waiting = index
            scene = xii.training_scene(rules, name, seed, index)
            changed = xii.changed_at("alternate", index)
            hit = waiting is not None and xii.affected(rules, scene)
            if hit:
                keys = [(s, t) for t in xii.needed_set(rules, scene) for s in (0, 1)
                        if rules.right(False, s, t) != rules.right(True, s, t)]
                known = [any(single(m, k, rules.right(changed, *k)) for m in lr.worlds) for k in keys]
                home_before = lr.home
            level = lr.level(scene)
            row = xii.run_episode(lr, rules, scene, changed, MAX_ACTIONS)
            acted = lr.acting
            lr.finish(level, row["solved"], len(scene.targets))
            if hit:
                out.append(dict(family=name, seed=seed, swap=waiting, success=bool(row["success"]), keys=len(keys),
                                unknown=known.count(False), wasted=len(row["log"]) - row["shortest"],
                                acted_other=acted != home_before, home_moved=lr.home != home_before, memories=len(lr.worlds)))
                waiting = None
json.dump(out, open(HERE / f"out_d_gap_{arm}_{first}.json", "w"))
from collections import Counter
c, k = Counter(), Counter()
for o in out:
    key = ("no rule held for some needed choice" if o["unknown"] else "every needed choice held somewhere")
    c[key] += 1; k[key] += o["success"]
print(arm, first, n, {a: f"{k[a]}/{c[a]}" for a in c}, "| wasted when all held:", sorted(Counter(o["wasted"] for o in out if not o["unknown"]).items()),
      "| home moved after the task", sum(o["home_moved"] for o in out), "of", len(out))
