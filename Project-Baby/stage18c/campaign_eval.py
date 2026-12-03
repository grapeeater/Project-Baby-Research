"""Resumable campaign probes on already consumed development cases."""
import argparse
import json
from itertools import product
from pathlib import Path

from stage18b import measure, study
from stage18b.run import switching
from stage18c import dev_near, dev_route


KEY = ("q7", "q8", "q9", "q10")
CYCLE_KEY = ("q5", "q7", "q8", "q9")
WORST_TWIN = ("q9", "q10", "q11", "q12")


def switch_case(task):
    key, seed, kind, arm = task
    _, _, worlds, names = study.four("sealed", key, seed)
    row = switching(worlds, names, seed, kind, make=lambda _: dev_route.make(arm))
    trace = measure.knowledge(row, worlds, names, kind)
    return dict(task=task, result=row, figures=measure.knowledge_summary([trace]))


def run_case(task):
    mode, case = task
    if mode == "switch":
        return switch_case(case)
    function = {"xvi": dev_route.run_xvi, "near": dev_near.one, "back": dev_route.run_back,
                "mix": mix_case, "planning": planning_case}[mode]
    return dict(task=task, result=function(case))


def mix_case(case):
    key, seed, share, arm = case
    audit = dev_near.c_tests
    worlds, labels, _, _ = audit.four(key, seed)
    near = audit.Near(worlds[0], audit.fam(key[3], seed), share, f"mix/{key[0]}/{key[3]}/{seed}/{share}")
    label = f"{key[0]}~{share}"
    learner = dev_near.make(arm)
    plan = [(worlds[0], labels[0], 90), (near, label, 30), (worlds[0], labels[0], 30),
            (near, label, 30), (worlds[0], labels[0], 30)]
    success, false, seen = audit.live(learner, plan, seed, "mix")
    a = audit.probe_scenes(worlds[0], labels[0] + "/mixaudit", seed, seen[0] | seen[2] | seen[4])
    d = audit.probe_scenes(near, label + "/mixaudit", seed, seen[1] | seen[3])
    return dict(success=success, false=false, a_acting=audit.as_she_acts(learner, worlds[0], a),
                d_acting=audit.as_she_acts(learner, near, d), a_alone=audit.established_alone(learner, worlds[0], a),
                d_alone=audit.established_alone(learner, near, d), facts=audit.facts(learner))


def planning_case(case):
    from stage17 import measure as planning
    from stage17.study import family

    name, seed, arm = case
    planning.ARMS[arm] = lambda _: dev_route.make(arm)
    rules = family(name, seed)
    learner, seen, mistakes, failures, _ = planning.train(rules, name, seed, arm)
    results, shortages = planning.test(learner, rules, name, seed, seen, planning.KINDS)
    return dict(results=results, shortages=shortages, training_false=mistakes, training_unsolved=failures)


def task_key(item):
    return json.dumps(item["task"] if isinstance(item, dict) else item)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("routing", "back", "near", "near-panel", "near-recovery", "safety", "planning", "mix"))
    parser.add_argument("output", type=Path)
    parser.add_argument("arms", help="comma-separated learner names")
    parser.add_argument("workers", type=int, choices=(1, 2, 3))
    args = parser.parse_args()
    arms = args.arms.split(",")
    if args.suite == "routing":
        work = [("back", ("f6", "alpha", 73001, arm)) for arm in arms]
        work += [("near", (KEY, seed, .6, arm)) for seed, arm in product((990101, 990102), arms)]
        work += [("xvi", (family, "alternate", 72005, arm))
                 for family, arm in product(("alpha", "g7", "k1", "f6"), arms)]
    elif args.suite == "back":
        work = [("back", (family, other, seed, arm)) for (family, other, seed), arm in product(
            (("f6", "alpha", 73001), ("s2", "g7", 73002), ("g7", "k1", 73003)), arms)]
    elif args.suite == "near":
        work = [("near", (KEY, seed, .6, arm))
                for seed, arm in product((990102, 990101), arms)]
    elif args.suite == "near-recovery":
        cases = [(("q9", "q10", "q11", "q12"), 990101, .45),
                 (("q9", "q10", "q11", "q12"), 990102, .45),
                 (("q1", "q3", "q5", "q7"), 990101, .75)]
        work = [("near", (*case, arm)) for case, arm in product(cases, arms)]
    elif args.suite == "near-panel":
        work = [("near", (key, seed, share, arm)) for key, seed, share, arm in product(
            (("q1", "q3", "q5", "q7"), KEY), (990101, 990102), (.45, .6, .75), arms)]
    elif args.suite == "safety":
        work = [(key, seed, kind, arm) for (key, seed, kind), arm in product(
            ((CYCLE_KEY, 99002, "cycle12"), (WORST_TWIN, 99003, "twin"),
             (CYCLE_KEY, 99002, "cycle6"), (CYCLE_KEY, 99002, "protect")), arms)]
    elif args.suite == "mix":
        work = [("mix", (("q1", "q3", "q5", "q7"), seed, .75, arm))
                for seed, arm in product(range(990101, 990104), arms)]
    else:
        work = [("planning", (family, 73001, arm)) for family, arm in product(("m1", "m2"), arms)]
    run = switch_case if args.suite == "safety" else run_case
    rows = dev_route.run_partial(args.output, work, run, args.workers, task_key)
    print(f"{len(rows)}/{len(work)} raw rows saved to {args.output}", flush=True)


if __name__ == "__main__":
    main()
