"""Temporary detailed trace of alternating-law behavior on one used development world."""
import collections
import json
import sys
from pathlib import Path

from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage17.explore import family
from stage18c.learner_route import CombinedRetained


class TraceFollow(CombinedRetained):
    def start(self, scene):
        self.route = []
        super().start(scene)

    def _take(self, index):
        self.route.append(("take", index, len(self.log)))
        super()._take(index)

    def _switch(self, index):
        self.route.append(("switch", index, len(self.log)))
        super()._switch(index)

    def finish(self, level, solved, size):
        route = list(self.route)
        before = len(self.events)
        super().finish(level, solved, size)
        self.last_route = route
        self.last_new_events = self.events[before:]


def memory_state(lr):
    out = []
    for i, memory in enumerate(lr.worlds):
        kinds = collections.Counter(kind for _, kind in lr.pend[i])
        singles = 0
        keys = []
        for c in memory["contexts"]:
            for key, mask in c.own.items():
                if not mask & (mask - 1):
                    singles += 1
                    keys.append((key, mask.bit_length() - 1))
        out.append(dict(index=i, core=lr._verified(lr.core[i]), view=lr._verified(memory),
                        pend=len(lr.pend[i]), kinds=dict(kinds), singles=singles,
                        sample=[(str(k), v) for k, v in keys[-4:]]))
    return out


def run(name="alpha", seed=72001, arm="followret"):
    rules = family(name, seed)
    lr = TraceFollow("baby")
    rows = []
    for index in range(180):
        scene = xii.training_scene(rules, name, seed, index)
        level = lr.level(scene)
        row = xii.run_episode(lr, rules, scene, xii.changed_at("alternate", index), MAX_ACTIONS)
        lr.finish(level, row["solved"], len(scene.targets))
        rows.append(dict(index=index, changed=xii.changed_at("alternate", index),
                         affected=bool(row["affected"]), success=bool(row["success"]),
                         log=row["log"], route=lr.last_route, new_events=lr.last_new_events,
                         home=lr.home, acting=lr.acting, fit=list(lr.fit), broken=list(lr.broken),
                         memories=memory_state(lr), events=dict(collections.Counter(lr.events))))
    return rows


def main():
    rows = run(*(sys.argv[1:] or []))
    out = Path("stage18c/dev/trace-alpha-combinedret.json")
    out.write_text(json.dumps(rows, indent=2))
    for start in (120, 130, 140, 150, 160, 170):
        hit = next((r for r in rows[start:start + 10] if r["affected"]), None)
        print("switch", start, "task", hit["index"], "changed", hit["changed"], "success", hit["success"],
              "route", hit["route"], "events", hit["new_events"], "home", hit["home"], "fit", hit["fit"])
        print(" log", hit["log"])
        print(" mem", [(m["index"], m["core"], m["view"], m["pend"], m["kinds"]) for m in hit["memories"]])
    print("wrote", out)


if __name__ == "__main__":
    main()
