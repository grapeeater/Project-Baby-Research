"""Stage XVIII-c development: controlled tests of Fable's memory-routing corrections.

Used worlds only; nothing here is a formal result.  Workers are capped at three by the owner.

py -3.12 -m stage18c.dev_route xvi <seeds> <workers> [arms] [first-seed]
    Stage XVI's own conditions and rows, arm by arm.
py -3.12 -m stage18c.dev_route back <seeds> <workers> [arms]
    a world, its changed law, another world, then the changed law again.
py -3.12 -m stage18c.dev_route failed [workers] [arms]
    the lifetime that failed Stage XVIII-b's P6.

arms: branch,follow,reuse,consult,combined,switch,b,c
Raw rows are written under `dev/` with the arm list in the file name.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEV = HERE / "dev"
ARMS = ("branch", "follow", "reuse", "consult", "combined")


def make(arm):
    if arm == "b":
        from stage18b.learner import Verified
        return Verified("baby")
    if arm == "c":
        from stage18c.learner import Contextual
        return Contextual("baby")
    if arm == "branch":
        from stage18c.learner_branch import Branching
        return Branching("baby")
    if arm == "switch":
        from stage18c.learner_switch import Switching
        return Switching("baby")
    from stage18c import learner_route
    kinds = dict(follow=learner_route.Following, reuse=learner_route.Reusing,
                 consult=learner_route.Consulting, combined=learner_route.Combined,
                 retain=learner_route.Retaining, followret=learner_route.FollowRetained,
                 combinedret=learner_route.CombinedRetained,
                 quick=learner_route.Quick, quickall=learner_route.QuickAll,
                 leading=learner_route.Leading, fast=learner_route.Fast, followretfast=learner_route.FollowRetainedFast,
                 combinedretfast=learner_route.CombinedRetainedFast,
                 fastkin=learner_route.FastKin, followretfastkin=learner_route.FollowRetainedFastKin,
                 followfast=learner_route.FollowFast, retainfast=learner_route.RetainFast,
                 followfastkin=learner_route.FollowFastKin, retainfastkin=learner_route.RetainFastKin,
                 followexact=learner_route.FollowingExact, frfexact=learner_route.FollowRetainedFastExact,
                 growfast=learner_route.GrowFast, growfollowfastkin=learner_route.GrowFollowFastKin,
                 frfkinlead=learner_route.FollowRetainedFastKinLead,
                 openfrfkin=learner_route.OpenFollowRetainedFastKin,
                 openclean=learner_route.OpenCleanFollowRetainedFastKin,
                 candidate=learner_route.Candidate, openfrf=learner_route.OpenFollowRetainedFast,
                 storeretfast=learner_route.StoreRetainedFast, storeretfastkin=learner_route.StoreRetainedFastKin,
                 hybrid=learner_route.HybridRetainedFastKin,
                 openturn=learner_route.OpenFollowRetainedFastKinTurn,
                 openquick=learner_route.OpenFollowRetainedFastKinQuick,
                 openaccum=learner_route.OpenFollowRetainedFastKinAccum,
                 openturnconsult=learner_route.OpenTurnConsulting,
                 openturnsafe=learner_route.OpenTurnSafeRetained,
                 openturnsafe2=learner_route.OpenTurnSafeStreak2,
                 openturnsafe3=learner_route.OpenTurnSafeStreak3,
                 openturnstrong=learner_route.OpenTurnStrongStreak2,
                 openturncopy=learner_route.OpenTurnCopied,
                 openturncopyclean=learner_route.OpenTurnCopyClean,
                 openturndispute=learner_route.OpenTurnHomeDisputed,
                 openturnlimit1=learner_route.OpenTurnHomeLimit1,
                 openturnlimithalf=learner_route.OpenTurnHomeLimitHalf,
                 openturnlimitturn=learner_route.OpenTurnHomeLimitTurn,
                 openturnyoung=learner_route.OpenTurnProtectYoung,
                 openturnnoclean=learner_route.OpenTurnNoCleanHome,
                 openturnyoungall=learner_route.OpenTurnProtectYoungAll,
                 openturnnoclean3=learner_route.OpenTurnNoCleanStreak3,
                 nocleanaccum=learner_route.OpenNoCleanAccum,
                 nocleanwindow=learner_route.OpenNoCleanWindow)
    if arm == "fix":
        from stage18c.learner_fix import Fixed
        return Fixed("baby")
    if arm in ("search", "corroborated", "tiebreak", "adopted", "accumulated",
               "adoptionsearch", "suffix", "evidencereturn", "discriminate", "evidencerouting", "verifiedchoice", "verifiedretry"):
        from stage18c.learner_campaign import (
            AccumulatedSettlement, AdoptedMemoryEvidence, CorroboratedSwitch,
            DiscriminatingFollow, EstablishedTieBreak, EvidenceReturn, EvidenceRouting, SearchEvidence, SearchSuffix,
            UnverifiedAdoptionSearch, VerifiedChoiceFirst, VerifiedRetry,
        )
        trials = {"search": SearchEvidence, "corroborated": CorroboratedSwitch,
                  "tiebreak": EstablishedTieBreak, "adopted": AdoptedMemoryEvidence,
                  "accumulated": AccumulatedSettlement, "adoptionsearch": UnverifiedAdoptionSearch,
                  "suffix": SearchSuffix, "evidencereturn": EvidenceReturn, "discriminate": DiscriminatingFollow,
                  "evidencerouting": EvidenceRouting, "verifiedchoice": VerifiedChoiceFirst, "verifiedretry": VerifiedRetry}
        return trials[arm]("baby")
    if arm not in kinds:
        raise ValueError(f"unknown arm {arm}")
    return kinds[arm]("baby")


def keep(name, rows, arms):
    DEV.mkdir(exist_ok=True)
    stamp = 1
    base = f"{name}-{'-'.join(arms)}"
    while (DEV / f"{base}-{stamp}.json.gz").exists():
        stamp += 1
    import gzip
    path = DEV / f"{base}-{stamp}.json.gz"
    with gzip.open(path, "wt") as handle:
        json.dump(rows, handle)
    print("raw", f"dev/{path.name}", flush=True)
    return path


def share(values):
    values = list(values)
    return round(sum(values) / len(values), 3) if values else None


def resume_rows(path, key_of, work):
    """Read finished rows from a JSONL file and return (rows, work still to do)."""
    rows = []
    if path.exists():
        rows = [json.loads(line) for line in path.open() if line.strip()]
    done = {key_of(row) for row in rows}
    return rows, [task for task in work if key_of(task) not in done]


def run_partial(path, work, function, workers, key_of):
    """Run missing rows, appending each finished one before starting the next result."""
    DEV.mkdir(exist_ok=True)
    rows, todo = resume_rows(path, key_of, work)
    if len(rows) != len(work):
        print(f"resuming: {len(rows)} of {len(work)} rows already present", flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool, path.open("a") as handle:
        running = [pool.submit(function, task) for task in todo]
        for future in as_completed(running):
            row = future.result()
            rows.append(row)
            handle.write(json.dumps(row) + chr(10))
            handle.flush()
    return rows


# ---- Stage XVI conditions ---------------------------------------------------------------
def run_xvi(task):
    """`dev_preserve.change`, plus the learner's events needed to tell the corrections apart."""
    from copy import copy
    from stage11.env import MAX_ACTIONS
    from stage12 import study as xii
    from stage16.measure import LENGTH
    from stage17.explore import family
    name, condition, seed, arm = task
    rules = family(name, seed)
    learner = make(arm)
    episodes, seen = [], set()
    for index in range(LENGTH):
        scene = xii.training_scene(rules, name, seed, index)
        level = learner.level(scene)
        row = xii.run_episode(learner, rules, scene, xii.changed_at(condition, index), MAX_ACTIONS)
        learner.finish(level, row["solved"], len(scene.targets))
        seen.add(xii.needed_set(rules, scene))
        episodes.append((bool(row["affected"]), bool(row["success"]), len(row["log"])))
    probes = []
    if condition == "change":
        for index in range(20):
            mine = copy(learner)
            mine.frozen = True
            scene = xii.probe_scene(rules, name, seed, "unaffected", index, seen)
            probes.append(bool(xii.run_episode(mine, rules, scene, True, 0)["success"]))
    return dict(family=name, condition=condition, seed=seed, arm=arm, episodes=episodes,
                probes=probes, false_rules=0,
                false_facts=xii.false_facts(rules, learner.relations),
                memories=len(learner.worlds),
                events={e: learner.events.count(e) for e in set(learner.events)},
                route_log=getattr(learner, "route_log", []))


def xvi(seeds, workers, arms):
    from stage16.measure import CONDITIONS, checks, summarize
    from stage18b.dev_preserve import WORLDS
    seeds = list(seeds)
    work = list(product(WORLDS, CONDITIONS, seeds, arms))
    key_of = lambda row: tuple(row) if isinstance(row, tuple) else (
        row["family"], row["condition"], row["seed"], row["arm"])
    part = DEV / f"route-xvi-{seeds[0]}-{len(seeds)}-{'-'.join(arms)}.jsonl"
    rows = run_partial(part, work, run_xvi, workers, key_of)
    keep(f"route-xvi-{seeds[0]}-{len(seeds)}", rows, arms)
    for arm in arms:
        mine = [r for r in rows if r["arm"] == arm]
        out = summarize(mine)
        print(f"{arm:8s}: " + json.dumps({k: (round(v, 3) if isinstance(v, float) else v)
                                          for k, v in out.items()
                                          if not k.endswith("_n") and k != "returns"}))
        print("          checks", {k: bool(v) for k, v in checks(out).items()},
              "| more than one memory", sum(r["memories"] > 1 for r in mine), "of", len(mine),
              "| branch/reuse/follow", sum(r["events"].get("branch", 0) for r in mine),
              sum(r["events"].get("reuse", 0) for r in mine),
              sum(r["events"].get("follow", 0) for r in mine))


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


def back(seeds, workers, arms):
    from stage18b.dev_preserve import WORLDS
    pairs = list(zip(WORLDS, WORLDS[1:] + WORLDS[:1]))
    seeds = list(seeds)
    work = [(a, b, s, arm) for (a, b), s, arm in product(pairs, seeds, arms)]
    key_of = lambda row: tuple(row) if isinstance(row, tuple) else (
        row["world"], row["other"], row["seed"], row["arm"])
    part = DEV / f"route-back-{seeds[0]}-{len(seeds)}-{'-'.join(arms)}.jsonl"
    rows = run_partial(part, work, run_back, workers, key_of)
    keep(f"route-back-{seeds[0]}-{len(seeds)}", rows, arms)
    for arm in arms:
        mine = [r for r in rows if r["arm"] == arm]
        hit = lambda r, v, n: [ok for affected, ok in r["visits"][v] if affected][:n]
        print(f"{arm:8s}: n {len(mine)} | first 5 back {share(x for r in mine for x in hit(r, 3, 5))}"
              f" | all affected back {share(x for r in mine for x in hit(r, 3, 99))}"
              f" | all 30 back {share(ok for r in mine for _, ok in r['visits'][3])}"
              f" | memories {share(r['memories'] for r in mine)}"
              f" | branches {sum(r['events'].get('branch', 0) for r in mine)}"
              f" reuse {sum(r['events'].get('reuse', 0) for r in mine)}"
              f" follow {sum(r['events'].get('follow', 0) for r in mine)}"
              f" forgot {sum(r['events'].get('forgot', 0) for r in mine)}")


# ---- the lifetime that failed P6 ---------------------------------------------------------
def run_failed(arm):
    from stage18b import measure, study
    from stage18b.run import lifetime
    key, seed = ["q7", "q8", "q9", "q10"], 99006
    worlds, labels, _, _ = study.four("sealed", key, seed)
    row = lifetime(worlds, labels, seed, "new", make=lambda _="baby": make(arm))
    trace = measure.knowledge(row, worlds, labels)
    false = [i for i, v in enumerate(trace["established"]) if v]
    return dict(arm=arm, false_tasks=len(false), most=max(trace["established"]),
                first=false[:1], success=[sum(v["success"]) for v in row["visits"]],
                bytes=row["bytes"], memories=row["visits"][-1]["memories"],
                facts_established=trace["facts_established"][-1],
                events={})


def failed(workers, arms):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(run_failed, arms))
    keep("route-failed", rows, arms)
    for row in rows:
        print(f"{row['arm']:8s}: false established tasks {row['false_tasks']} (most {row['most']})"
              f" | success by visit {row['success']} | memories {row['memories']} | bytes"
              f" {row['bytes']:,} | established {row['facts_established']}")


def main(argv):
    mode = argv[0]
    if mode == "xvi":
        first = int(argv[4]) if len(argv) > 4 else 72001
        xvi(range(first, first + int(argv[1])), int(argv[2]),
            tuple(argv[3].split(",")) if len(argv) > 3 else ARMS)
    elif mode == "back":
        back(range(73001, 73001 + int(argv[1])), int(argv[2]),
             tuple(argv[3].split(",")) if len(argv) > 3 else ARMS)
    elif mode == "failed":
        failed(int(argv[1]) if len(argv) > 1 else 3,
               tuple(argv[2].split(",")) if len(argv) > 2 else ARMS)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
