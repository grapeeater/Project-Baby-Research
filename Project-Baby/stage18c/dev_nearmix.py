"""Development probe: a look-alike world alternating with its source world.

This is the merge-punishing case Fable asked for before registration. It is not a registered row.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import stage18c.dev_near as near_dev
from b_common import SETS

c_tests = near_dev.c_tests
HERE = Path(__file__).resolve().parent


def run_mix(task):
    key, seed, share, arm = task
    worlds, labels, _, _ = c_tests.four(key, seed)
    x = c_tests.fam(key[3], seed)
    near = c_tests.Near(worlds[0], x, share, f"mix/{key[0]}/{key[3]}/{seed}/{share}")
    lr = near_dev.make(arm)
    label = f"{key[0]}~{share}"
    plan = [(worlds[0], labels[0], 90), (near, label, 30), (worlds[0], labels[0], 30),
            (near, label, 30), (worlds[0], labels[0], 30)]
    succ, false, seen = c_tests.live(lr, plan, seed, "mix")
    qa = c_tests.probe_scenes(worlds[0], labels[0] + "/mixaudit", seed, seen[0] | seen[2] | seen[4])
    qd = c_tests.probe_scenes(near, label + "/mixaudit", seed, seen[1] | seen[3])
    return dict(key=key, seed=seed, share=share, arm=arm,
                success=[sum(x) for x in succ], first30=[sum(x[:30]) for x in succ],
                false_tasks=sum(v > 0 for v in false), most=max(false), memories=len(lr.worlds),
                facts=c_tests.facts(lr), events={e: lr.events.count(e) for e in set(lr.events)},
                a_alone=c_tests.established_alone(lr, worlds[0], qa),
                a_acting=c_tests.as_she_acts(lr, worlds[0], qa),
                d_alone=c_tests.established_alone(lr, near, qd),
                d_acting=c_tests.as_she_acts(lr, near, qd))


def main():
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    arms = sys.argv[3].split(",") if len(sys.argv) > 3 else ["branch", "openfrfkin"]
    shares = [float(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else [0.75]
    set_i = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    work = [(SETS[set_i], 990101 + seed, share, arm)
            for seed in range(seeds) for share in shares for arm in arms]
    out = HERE / "dev" / f"nearmix-{set_i}-{seeds}-{'-'.join(arms)}.jsonl"
    rows = []
    with ProcessPoolExecutor(max_workers=workers) as pool, out.open("a") as handle:
        waiting = [pool.submit(run_mix, task) for task in work]
        for future in as_completed(waiting):
            row = future.result()
            rows.append(row)
            handle.write(json.dumps(row) + chr(10))
            handle.flush()
    for row in rows:
        print(json.dumps(row))
    print("wrote", out)


if __name__ == "__main__":
    main()
