"""Final campaign runner: existing development suites, any learner arm, resumable.

Every lifetime runs in a fresh process with BLAS threads pinned to one (the mode the post-Fable
campaign found byte-for-byte repeatable on this machine). At most three workers (owner's limit).
Rows are appended to a JSONL file as they finish; running the same command again resumes.

py -3.12 -m stage18c.final.run xvi     <out.jsonl> <arms> <seeds, e.g. 72002,72005,72007> [workers]
py -3.12 -m stage18c.final.run near    <out.jsonl> <arms> [workers] [--cases i,j,...] [--shares .45,.6,.75]
py -3.12 -m stage18c.final.run back    <out.jsonl> <arms> [workers]
py -3.12 -m stage18c.final.run failed  <out.jsonl> <arms> [workers]
py -3.12 -m stage18c.final.run safety  <out.jsonl> <arms> [workers]
py -3.12 -m stage18c.final.run planning <out.jsonl> <arms> [workers]
py -3.12 -m stage18c.final.run mix     <out.jsonl> <arms> [workers]

Arms: any name `stage18c.dev_route.make` accepts, plus the campaign corrections in
`stage18c.final.learner.CLASSES` and two reproduction probes (`noadoptkin`, `guard`).
An unknown name is an error; nothing is substituted.
"""
import os

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_name] = "1"          # inherited by every worker process

import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402
from itertools import product  # noqa: E402
from pathlib import Path  # noqa: E402

from stage18c import dev_route  # noqa: E402

_route_make = dev_route.make


def make(arm):
    from stage18c.final.learner import CLASSES
    if arm in CLASSES:
        return CLASSES[arm]("baby")
    if arm == "noadoptkin":
        from stage18c.xvi_quick import NoAdoptKin
        return NoAdoptKin("baby")
    if arm == "guard":
        from stage18c.learner_guard import Guarded
        return Guarded("baby")
    return _route_make(arm)


dev_route.make = make                 # every existing suite dispatches through this name

NEAR_SEEDS = (990101, 990102)
SHARES = (0.45, 0.6, 0.75)


def near_cases(shares=SHARES):
    from stage18c.dev_near import SETS
    return [(tuple(key), seed, share) for key in SETS for seed in NEAR_SEEDS for share in shares]


def run_task(task):
    suite, case = task
    started = time.perf_counter()
    if suite == "xvi":
        result = dev_route.run_xvi(tuple(case))
    elif suite == "near":
        from stage18c import dev_near
        key, seed, share, arm = case
        result = dev_near.one((list(key), seed, share, arm))
    elif suite == "back":
        result = dev_route.run_back(tuple(case))
    elif suite == "failed":
        result = dev_route.run_failed(case[0])
    elif suite == "safety":
        from stage18c import campaign_eval
        result = campaign_eval.switch_case(tuple(case))
        result["task"] = list(result["task"])
    elif suite == "planning":
        from stage18c import campaign_eval
        result = campaign_eval.planning_case(tuple(case))
    elif suite == "mix":
        from stage18c import campaign_eval
        key, seed, share, arm = case
        result = campaign_eval.mix_case((list(key), seed, share, arm))
    else:
        raise ValueError(suite)
    return dict(suite=suite, case=json.loads(json.dumps(case)), result=result,
                seconds=round(time.perf_counter() - started, 3), pid=os.getpid())


def tasks_for(suite, arms, argv):
    if suite == "xvi":
        from stage16.measure import CONDITIONS
        from stage18b.dev_preserve import WORLDS
        seeds = [int(x) for x in argv[0].split(",")]
        return [("xvi", (w, c, s, a)) for w, c, s, a in product(WORLDS, CONDITIONS, seeds, arms)]
    if suite == "near":
        shares = SHARES
        if "--shares" in argv:
            shares = tuple(float(x) for x in argv[argv.index("--shares") + 1].split(","))
        cases = near_cases(shares)
        if "--cases" in argv:
            wanted = [int(x) for x in argv[argv.index("--cases") + 1].split(",")]
            cases = [cases[i] for i in wanted]
        return [("near", (key, seed, share, arm)) for (key, seed, share), arm in product(cases, arms)]
    if suite == "back":
        from stage18b.dev_preserve import WORLDS
        pairs = list(zip(WORLDS, WORLDS[1:] + WORLDS[:1]))
        return [("back", (a, b, s, arm)) for (a, b), s, arm in product(pairs, (73001, 73002, 73003), arms)]
    if suite == "failed":
        return [("failed", (arm,)) for arm in arms]
    if suite == "safety":
        from stage18c.campaign_eval import CYCLE_KEY, WORST_TWIN
        cases = ((CYCLE_KEY, 99002, "cycle12"), (WORST_TWIN, 99003, "twin"),
                 (CYCLE_KEY, 99002, "cycle6"), (CYCLE_KEY, 99002, "protect"))
        return [("safety", (key, seed, kind, arm)) for (key, seed, kind), arm in product(cases, arms)]
    if suite == "planning":
        return [("planning", (family, 73001, arm)) for family, arm in product(("m1", "m2"), arms)]
    if suite == "mix":
        return [("mix", (("q1", "q3", "q5", "q7"), seed, .75, arm))
                for seed, arm in product(range(990101, 990104), arms)]
    raise SystemExit(__doc__)


def key_of(task):
    return json.dumps([task[0], json.loads(json.dumps(task[1]))])


def main(argv):
    suite, out, arms = argv[0], Path(argv[1]), argv[2].split(",")
    rest = argv[3:]
    for arm in arms:                        # fail fast on an unknown arm, in the parent
        make(arm)
    work = tasks_for(suite, arms, rest)
    numbers = [x for x in rest if x.isdigit()]
    workers = min(3, int(numbers[-1])) if numbers and suite != "xvi" else 3
    if suite == "xvi" and len(rest) > 1 and rest[1].isdigit():
        workers = min(3, int(rest[1]))
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.open(encoding="utf-8"):
            if line.strip():
                row = json.loads(line)
                done.add(key_of((row["suite"], row["case"])))
    todo = [t for t in work if key_of(t) not in done]
    print(f"{suite}: {len(work)} tasks, {len(work) - len(todo)} already present, {workers} workers",
          flush=True)
    with ProcessPoolExecutor(max_workers=workers, max_tasks_per_child=1) as pool, \
            out.open("a", encoding="utf-8", newline="\n") as handle:
        futures = [pool.submit(run_task, t) for t in todo]
        for number, future in enumerate(as_completed(futures), 1):
            row = future.result()
            handle.write(json.dumps(row) + "\n")
            handle.flush()
            print(f"{number}/{len(todo)} {row['case']} {row['seconds']}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
