"""Rerun a sample of the formal Stage XVIII-b runs with the frozen learner on audit physics and
compare every learning action with the saved record (examinations are not repeated here).

py -3.12 stage18c/audit/b_rerun.py <workers>     writes out_b_rerun.txt
"""
import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor

from b_common import HERE, ROOT, SETS, drive, four, scene_for, schedule


def run(task):
    key, seed, kind = task
    from stage18b.learner import Verified
    worlds, labels, twins, twin_labels = four(key, seed)
    lr = Verified("baby")
    logs, acted = [], []
    if kind == "life":
        plan = [(w, 120, n) for n, w in enumerate((0, 1, 2, 0, 3))]
        use, lab = worlds, labels
    else:
        plan = [(w, c, f"{kind}{n}") for n, (w, c, _) in enumerate(schedule(kind))]
        use, lab = twins, twin_labels
    for w, count, phase in plan:
        for i in range(count):
            sc = scene_for(use[w], lab[w], seed, phase, i)
            level = lr.level(sc)
            row = drive(lr, use[w], sc, False, 80)
            lr.finish(level, row["solved"], len(sc.targets))
            logs.append([list(a) for a in row["log"]])
            acted.append(lr.acted)
    return dict(key=key, seed=seed, kind=kind, logs=logs, acted=acted)


if __name__ == "__main__":
    workers = int(sys.argv[1])
    work = [(key, 99001 + i % 6, "life") for i, key in enumerate(SETS)] + [(SETS[i], 99004, kind) for i, kind in enumerate(("protect", "twin", "cycle12", "cycle6"))]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        outs = list(pool.map(run, work, chunksize=1))
    d = json.load(gzip.open(ROOT / "stage18b" / "results" / "record.json.gz", "rt"))
    same = tasks = 0
    for o in outs:
        if o["kind"] == "life":
            saved = next(r for r in d["rows"] if r["arm"] == "new" and r["key"] == o["key"] and r["seed"] == o["seed"])
        else:
            saved = next(r for r in d["switched"] if r["kind"] == o["kind"] and r["key"] == o["key"] and r["seed"] == o["seed"])
        logs = [lg for v in saved["visits"] for lg in v["logs"]]
        acted = [a for v in saved["visits"] for a in v["acted"]]
        same += logs == o["logs"] and acted == o["acted"]
        tasks += len(logs)
    text = f"runs repeated with the frozen learner on audit physics: {len(outs)} ({tasks} tasks); identical action for action and memory for memory: {same}\n"
    print(text)
    open(HERE / "out_b_rerun.txt", "w").write(text)
