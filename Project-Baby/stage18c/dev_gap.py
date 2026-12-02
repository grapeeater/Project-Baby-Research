"""Development version of Fable's gap probe for controlled routing arms."""
import json
import sys
from collections import Counter
from pathlib import Path

from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage18b.dev_preserve import WORLDS, family
from stage18c.dev_route import DEV, make


def single(memory, key, right):
    return any(c.own.get(key, 0) == 1 << right for c in memory["contexts"])


def probe(arm, seed):
    out = []
    for name in WORLDS:
        rules, lr, waiting = family(name, seed), make(arm), None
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
                out.append(dict(family=name, seed=seed, swap=waiting, success=bool(row["success"]),
                                keys=len(keys), unknown=known.count(False),
                                wasted=len(row["log"]) - row["shortest"],
                                acted_other=acted != home_before,
                                home_moved=lr.home != home_before, memories=len(lr.worlds)))
                waiting = None
    return out


def main():
    arm, seed = sys.argv[1], int(sys.argv[2])
    out = probe(arm, seed)
    path = DEV / f"route-gap-{arm}-{seed}.json"
    path.write_text(json.dumps(out))
    counts, solved = Counter(), Counter()
    for row in out:
        key = "some-needed-choice-unknown" if row["unknown"] else "all-needed-held"
        counts[key] += 1
        solved[key] += row["success"]
    print(arm, seed, {k: f"{solved[k]}/{counts[k]}" for k in counts},
          "unknown-rows", sum(row["unknown"] > 0 for row in out), "of", len(out),
          "home moved", sum(row["home_moved"] for row in out), "wrote", path)


if __name__ == "__main__":
    main()
