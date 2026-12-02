"""Diagnostic trace for the look-alike-world regression (development only)."""
import json
import sys
from copy import copy
from pathlib import Path

import stage18c.dev_near as near_dev
from stage18c.dev_near import c_tests
from b_common import drive, probe_scenes


def one(arm, share=0.75, set_index=0, seed=990101):
    from b_common import SETS, four, fam, scene_for, key_of
    key = SETS[set_index]
    worlds, labels, _, _ = four(key, seed)
    x = fam(key[3], seed)
    near = c_tests.Near(worlds[0], x, share, f"{key[0]}/{key[3]}/{seed}/{share}")
    c_tests.make = near_dev.make
    lr = c_tests.make(arm)
    plan = [(worlds[0], labels[0], 120), (worlds[1], labels[1], 120), (worlds[2], labels[2], 120),
            (worlds[0], labels[0], 120), (near, labels[0] + "~", 120)]
    succ, false, seen = c_tests.live(lr, plan, seed, "near")
    scenes = probe_scenes(near, labels[0] + "~/audit", seed, seen[4])
    rows = []
    known = None
    for n, sc in enumerate(scenes):
        mine = copy(lr)
        mine.frozen = True
        mine.identified = known
        out = drive(mine, near, sc, False, 0)
        rows.append(dict(n=n, success=out["success"], home=mine.home, acting=mine.acting,
                         solved=out["solved"], targets=len(sc.targets)))
        known = mine.keep_context()
    result = dict(arm=arm, success=[sum(s) for s in succ], events={e: lr.events.count(e) for e in set(lr.events)},
                  home=lr.home, acting=lr.acting, ids=list(lr.ids), fit=list(lr.fit), broken=list(lr.broken),
                  kin=[sorted(x) for x in getattr(lr, "kin", [])], route_log=getattr(lr, "route_log", []), probes=rows,
                  probe_success=sum(r["success"] for r in rows) / len(rows), memories=len(lr.worlds),
                  false_tasks=sum(v > 0 for v in false), most=max(false))
    out = Path("stage18c/dev") / f"trace-near-{arm}-{share}-{seed}.json"
    out.write_text(json.dumps(result, indent=1) + chr(10))
    print(json.dumps({k: v for k, v in result.items() if k != "probes"}))
    print("probe_success", result["probe_success"], "wrote", out)


if __name__ == "__main__":
    one(sys.argv[1] if len(sys.argv) > 1 else "openturnsafe")
