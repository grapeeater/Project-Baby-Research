"""More development checks for the three learners (Stage XVIII-b, XVIII-c, the auditor's sketch).

py -3.12 stage18c/audit/c_more.py xvi <seeds> <workers>
        Stage XVI conditions and rows on used worlds (the implementer's own check, stage physics)
py -3.12 stage18c/audit/c_more.py switch <seeds> <workers>
        the four Stage XVIII-b switching schedules on the q sets (now used), audit physics:
        false established facts, task success, established facts at the end
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product

from b_common import HERE, SETS, four, schedule
from c_tests import ARMS, facts, live, make, mean


def run_xvi(task):
    from stage18b import dev_preserve
    name, condition, seed, arm = task
    dev_preserve.ARMS[arm] = lambda _="baby": make(arm)
    row = dev_preserve.change((name, condition, seed, arm))
    return row


def run_switch(task):
    key, seed, kind, arm = task
    _, _, worlds, labels = four(key, seed)
    lr = make(arm)
    plan = schedule(kind)
    # live() takes one table per visit; give it the distinct worlds in order of first visit
    from a18_common import Table, drive, mem_false, scene_for
    tables, seen_w, false, succ = {}, [], [], []
    for n, (w, count, _) in enumerate(plan):
        if w not in tables:
            tables[w] = Table(worlds[w])
        for i in range(count):
            sc = scene_for(worlds[w], labels[w], seed, f"{kind}{n}", i)
            level = lr.level(sc)
            row = drive(lr, worlds[w], sc, False, 80)
            lr.finish(level, row["solved"], len(sc.targets))
            succ.append(int(row["success"]))
            false.append(sum(min(sum(mem_false(t, m)) for t in tables.values()) for m in lr.core))
    return dict(key=key, seed=seed, kind=kind, arm=arm, success=mean(succ), most=max(false), facts=facts(lr), memories=len(lr.worlds),
                events={e: lr.events.count(e) for e in set(lr.events)})


if __name__ == "__main__":
    mode, n, workers = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    text = ""
    if mode == "xvi":
        from stage16.measure import CONDITIONS, checks, summarize
        from stage18b.dev_preserve import WORLDS
        work = list(product(WORLDS, CONDITIONS, range(72001, 72001 + n), ARMS))
        with ProcessPoolExecutor(max_workers=workers) as pool:
            outs = list(pool.map(run_xvi, work, chunksize=1))
        for arm in ARMS:
            mine = [r for r in outs if r["arm"] == arm]
            s = summarize(mine)
            text += (f"{arm:6s}: " + json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items() if not k.endswith("_n") and k != "returns"})
                     + f"\n        checks {json.dumps({k: bool(v) for k, v in checks(s).items()})} | lifetimes with more than one memory {sum(r['memories'] > 1 for r in mine)} of {len(mine)}\n")
    else:
        work = [(key, seed, kind, arm) for key in SETS for seed in range(990201, 990201 + n) for kind in ("protect", "twin", "cycle12", "cycle6") for arm in ARMS]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            outs = list(pool.map(run_switch, work, chunksize=1))
        for kind in ("protect", "twin", "cycle12", "cycle6"):
            for arm in ARMS:
                m = [o for o in outs if o["kind"] == kind and o["arm"] == arm]
                text += (f"{kind:8s} {arm:6s}: n {len(m)} | lifetimes with a false established fact {sum(o['most'] > 0 for o in m)} (most {max(o['most'] for o in m)})"
                         f" | task success {mean(o['success'] for o in m):.3f} | established facts at end {mean(o['facts'] for o in m):.0f}"
                         f" | memories {mean(o['memories'] for o in m):.2f} | branches {sum(o['events'].get('branch', 0) for o in m)}\n")
    json.dump(outs, open(HERE / f"out_c_{mode}.json", "w"))
    print(text)
    open(HERE / f"out_c_{mode}.txt", "w").write(text)
