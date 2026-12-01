"""Stage XVIII-c development: the Stage XVIII-b, XVIII-c and branching learners side by side.

py -3.12 -m stage18c.dev_branch failed                 the lifetime that failed P6, judged by
                                                       Stage XVIII-b's own measure (3 workers)
py -3.12 -m stage18c.dev_branch back <seeds> <workers> [arms] a world, its changed law, another
                                                       world, then the changed law again
py -3.12 -m stage18c.dev_branch xvi <seeds> <workers> [arms] Stage XVI conditions and rows
py -3.12 -m stage18c.dev_branch single <seeds>         one unchanged world, action for action
py -3.12 -m stage18c.dev_branch donly <workers>        D's questions from established knowledge alone,
                                                       at the end of every formal lifetime

Everything here is development on used worlds. Raw rows are written as they finish under `dev/`.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEV = HERE / "dev"
ARMS = ("b", "c", "branch")


def make(arm):
    if arm == "b":
        from stage18b.learner import Verified
        return Verified("baby")
    if arm == "c":
        from stage18c.learner import Contextual
        return Contextual("baby")
    if arm == "switch":
        from stage18c.learner_switch import Switching
        return Switching("baby")
    from stage18c.learner_branch import Branching
    return Branching("baby")


def keep(name, rows):
    DEV.mkdir(exist_ok=True)
    stamp = 1
    while (DEV / f"{name}-{stamp}.json.gz").exists():
        stamp += 1
    import gzip
    with gzip.open(DEV / f"{name}-{stamp}.json.gz", "wt") as handle:
        json.dump(rows, handle)
    print("raw", f"dev/{name}-{stamp}.json.gz", flush=True)
    return stamp


def share(values):
    values = list(values)
    return round(sum(values) / len(values), 3) if values else None


# ---- the lifetime that failed P6 -------------------------------------------------------
FAILED_KEY, FAILED_SEED = ["q7", "q8", "q9", "q10"], 99006


def run_failed(arm):
    from stage18b import measure, study
    from stage18b.run import lifetime
    worlds, labels, _, _ = study.four("sealed", FAILED_KEY, FAILED_SEED)
    row = lifetime(worlds, labels, FAILED_SEED, "new", make=lambda _="baby": make(arm))
    trace = measure.knowledge(row, worlds, labels)
    false = [i for i, v in enumerate(trace["established"]) if v]
    return dict(arm=arm, false_tasks=len(false), most=max(trace["established"]),
                first=false[:1], success=[sum(v["success"]) for v in row["visits"]],
                bytes=row["bytes"], memories=row["visits"][-1]["memories"],
                alone={f"v{n} w{w}": e["share"] for n, v in enumerate(row["visits"])
                       for w, e in v.get("core_exams", {}).items()},
                facts_established=trace["facts_established"][-1],
                assumed_false=sum(v > 0 for v in trace["supposed"]))


def failed(workers=3, arms=ARMS):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(run_failed, arms))
    keep("branch-failed", rows)
    for row in rows:
        print(f"{row['arm']:6s}: false established tasks {row['false_tasks']} (most {row['most']})"
              f" | success by visit {row['success']} | memories {row['memories']} | bytes"
              f" {row['bytes']:,} | established {row['facts_established']} | false assumptions"
              f" {row['assumed_false']}")
        print("        established alone", row["alone"])


# ---- a changed law, another world, and back ---------------------------------------------
def run_back(task):
    from stage11.env import MAX_ACTIONS
    from stage12 import study as xii
    from stage17.explore import family

    name, other, seed, arm = task
    x, y = family(name, seed), family(other, seed)
    learner = make(arm)
    plan = [(x, name, False, 90), (x, name, True, 90), (y, other, False, 60), (x, name, True, 30)]
    visits, number = [], 0
    for rules, label, changed, count in plan:
        success = []
        for _ in range(count):
            scene = xii.training_scene(rules, label, seed, number)
            level = learner.level(scene)
            row = xii.run_episode(learner, rules, scene, changed, MAX_ACTIONS)
            learner.finish(level, row["solved"], len(scene.targets))
            success.append((bool(row["affected"]), bool(row["success"])))
            number += 1
        visits.append(success)
    return dict(world=name, other=other, seed=seed, arm=arm, visits=visits,
                memories=len(learner.worlds),
                events={e: learner.events.count(e) for e in set(learner.events)})


def back(seeds, workers, arms=ARMS):
    from stage18b.dev_preserve import WORLDS
    pairs = list(zip(WORLDS, WORLDS[1:] + WORLDS[:1]))
    work = [(a, b, s, arm) for (a, b), s, arm in product(pairs, seeds, arms)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(run_back, work, chunksize=1))
    keep("branch-back", rows)
    for arm in arms:
        mine = [r for r in rows if r["arm"] == arm]
        hit = lambda r, v, n: [ok for affected, ok in r["visits"][v] if affected][:n]
        print(f"{arm:6s}: n {len(mine)} | affected tasks solved: last 5 before leaving"
              f" {share(x for r in mine for x in hit(r, 1, 99)[-5:])}"
              f" | first 5 back {share(x for r in mine for x in hit(r, 3, 5))}"
              f" | all affected back {share(x for r in mine for x in hit(r, 3, 99))}"
              f" | all 30 back {share(ok for r in mine for _, ok in r['visits'][3])}"
              f" | memories {share(r['memories'] for r in mine)}"
              f" | branches {sum(r['events'].get('branch', 0) for r in mine)}"
              f" | forgot {sum(r['events'].get('forgot', 0) for r in mine)}")


# ---- Stage XVI conditions ---------------------------------------------------------------
def run_xvi(task):
    from stage18b import dev_preserve
    name, condition, seed, arm = task
    dev_preserve.ARMS[arm] = lambda _="baby": make(arm)
    return dev_preserve.change((name, condition, seed, arm))


def xvi(seeds, workers, arms=ARMS):
    from stage16.measure import CONDITIONS, checks, summarize
    from stage18b.dev_preserve import WORLDS
    work = list(product(WORLDS, CONDITIONS, seeds, arms))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(run_xvi, work, chunksize=1))
    keep("branch-xvi", rows)
    for arm in arms:
        mine = [r for r in rows if r["arm"] == arm]
        out = summarize(mine)
        print(f"{arm:6s}: " + json.dumps({k: (round(v, 3) if isinstance(v, float) else v)
                                          for k, v in out.items()
                                          if not k.endswith("_n") and k != "returns"}))
        print("        checks", {k: bool(v) for k, v in checks(out).items()},
              "| more than one memory", sum(r["memories"] > 1 for r in mine), "of", len(mine))


# ---- one unchanged world ---------------------------------------------------------------
def run_single(task):
    from stage18.run import probe_scenes, scene_for, train
    from stage17.devlocks import locked
    from stage18b.facts import facts_of
    name, seed = task
    rules = locked(name, 72001 + (seed % 2))
    if rules is None:
        return None
    learners = [make("b"), make("branch"), make("c")]
    seen = [set(), set(), set()]
    first = [None, None]
    for index in range(150):
        scene = scene_for(rules, name, seed, "identity", index)
        logs = [train(l, rules, scene, s)["log"] for l, s in zip(learners, seen)]
        for which in (0, 1):
            if logs[which] != logs[0] and first[which] is None:
                first[which] = index
    facts = [facts_of(m) for l in learners for m in l.core]
    b, branch, c = (len(l.core) for l in learners)
    return dict(name=name, seed=seed, first_different_branch=first[1], first_different_c=first[0],
                same_established_branch=facts[:b] == facts[b:b + branch],
                same_established_c=facts[:b] == facts[b + branch:],
                questions=len(probe_scenes(rules, name, seed, seen[0])),
                memories=[b, branch, c])


def single(seeds):
    from stage18b.dev_preserve import WORLDS
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows = [r for r in pool.map(run_single, product(WORLDS, seeds)) if r]
    keep("branch-single", rows)
    print(f"{len(rows)} lifetimes | tree differs from Stage XVIII-b:"
          f" actions {sum(r['first_different_branch'] is not None for r in rows)},"
          f" established {sum(not r['same_established_branch'] for r in rows)}"
          f" | XVIII-c differs: actions {sum(r['first_different_c'] is not None for r in rows)},"
          f" established {sum(not r['same_established_c'] for r in rows)}")


# ---- a first look at the switching schedules --------------------------------------------
def run_smoke(kind):
    from stage18b import measure, study as xviiib
    from stage18b.run import switching
    worlds, labels, _, _ = xviiib.four("sealed", ["q1", "q3", "q5", "q7"], 99001)
    row = switching(worlds, labels, 99001, kind, make=lambda _="baby": make("branch"))
    trace = measure.knowledge(row, worlds, labels, kind)
    return dict(kind=kind, most=max(trace["established"]), bytes=row["bytes"],
                memories=max(v.get("memories", 0) for v in row["visits"]),
                visits=len(row["visits"]), success=round(
                    sum(sum(v["success"]) for v in row["visits"]) /
                    sum(len(v["success"]) for v in row["visits"]), 3))


def smoke(workers=3):
    from stage18b.run import SCHEDULES
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(run_smoke, SCHEDULES))
    for row in rows:
        print(row)


# ---- what she knows about D from established knowledge alone ----------------------------
def run_donly(task):
    """The lifetime as registered, then D's own questions answered from established knowledge only.

    This is the measurement the independent auditor found missing: P6 examines A, B and C, never D,
    so a learner could pass it by establishing nothing about D.
    """
    from stage18.run import ORDER, VISIT, probe, probe_scenes, scene_for, train
    from stage18b import study as xviiib
    from stage18b.run import established_only

    source, key, seed = task
    worlds, labels, _, _ = xviiib.four(source, key, seed)
    learner = make("branch")
    seen = [set() for _ in worlds]
    for visit, w in enumerate(ORDER):
        for index in range(VISIT):
            train(learner, worlds[w], scene_for(worlds[w], labels[w], seed, visit, index), seen[w])
    questions = probe_scenes(worlds[3], labels[3], seed, seen[3])
    share, strict, _ = probe(established_only(learner), worlds[3], questions)
    return dict(key=key, seed=seed, d_alone=share, d_alone_strict=strict,
                memories=len(learner.core), d_questions=len(questions))


def donly(workers=6):
    from stage18b import study as xviiib
    formal = xviiib.load(xviiib.HERE / "results")
    tasks = [(t[0], t[1], t[2]) for t in formal["lives"] if t[3] == "new"]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(run_donly, tasks, chunksize=1))
    keep("branch-donly", rows)
    values = sorted(r["d_alone"] for r in rows)
    print(f"{len(rows)} lifetimes | D answered from established knowledge alone: mean"
          f" {sum(values) / len(values):.3f}, least {values[0]:.3f}, lifetime median"
          f" {values[len(values) // 2]:.3f}, at or above 90% in"
          f" {sum(v >= 0.9 - 1e-9 for v in values)} of {len(values)}"
          f" | memories {min(r['memories'] for r in rows)}-{max(r['memories'] for r in rows)}")


def main(argv):
    mode = argv[0]
    if mode == "failed":
        failed(int(argv[1]) if len(argv) > 1 else 3,
               tuple(argv[2].split(",")) if len(argv) > 2 else ARMS)
    elif mode == "back":
        back(range(73001, 73001 + int(argv[1])), int(argv[2]),
             tuple(argv[3].split(",")) if len(argv) > 3 else ARMS)
    elif mode == "xvi":
        first = int(argv[4]) if len(argv) > 4 else 72001
        xvi(range(first, first + int(argv[1])), int(argv[2]),
            tuple(argv[3].split(",")) if len(argv) > 3 else ARMS)
    elif mode == "donly":
        donly(int(argv[1]) if len(argv) > 1 else 6)
    elif mode == "single":
        single(range(79001, 79001 + int(argv[1])))
    elif mode == "smoke":
        smoke()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
