"""Check saved Stage XII results. py -3.12 -m stage12.verify

Physics, shortest solutions, needed sets and the rule check come from stage11.verify, which does
not use env.Episode and was confirmed by that stage's audit. For every lifetime: replay each
logged action, regenerate each task, check probe novelty, rerun the learner and compare every
newly written choice rule with the law then in force, and check every prerequisite fact.
"""
import gzip
import json
import pickle
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from stage11.env import MAX_ACTIONS
from stage11.verify import check_row, drive, needed
from stage12.learner import Learner, TUPLES
from stage12.study import changed_at, family, probe_scene, training_scene

RESULTS = Path(__file__).resolve().parent / "results"


def false_facts(rules, relations):
    def required(pair):
        t, u = TUPLES[pair // 64], TUPLES[pair % 64]
        return t != u and rules.requires(t, u)

    return int(sum(required(p) for p in relations.no)
               + sum(not required(p) for p in relations.yes)
               + sum(not any(required(p) for p in group) for group in relations.some))


def check_file(path):
    with gzip.open(path, "rt") as handle:
        data = json.load(handle)
    name, condition, seed, arm = (data[k] for k in ("family", "condition", "lifetime", "arm"))
    rules = family(name, seed)
    learner = Learner(arm)
    seen, false_rules, written, actions = set(), 0, 0, 0

    def check_probes(when, source):
        nonlocal actions
        rows = [p for p in data["probes"] if p["when"] == when]
        if not rows:
            return 0
        pickle.loads(source).relations.hypotheses()
        for row in rows:
            targets, goals = check_row(rules, row)
            scene = probe_scene(rules, name, seed, row["kind"], row["index"], seen)
            assert (scene.targets, scene.goals) == (targets, goals), "Probe task differs"
            assert row["changed"] == (when == "after")
            if row["kind"] != "unaffected":
                assert needed(rules, targets, goals) not in seen, "Probe was not new"
            copy = Learner(arm) if arm == "blank" else pickle.loads(source)
            copy.frozen = True
            log, _, _ = drive(copy, rules, scene, row["changed"], 0, False)
            assert log == row["log"], "Probe did not reproduce"
            actions += len(row["log"])
        return len(rows)

    for index, row in enumerate(data["episodes"]):
        if condition == "change" and index == 90:
            check_probes("before", pickle.dumps(learner))
        targets, goals = check_row(rules, row)
        scene = training_scene(rules, name, seed, index)
        assert (scene.targets, scene.goals) == (targets, goals), "Training task differs"
        assert row["changed"] == changed_at(condition, index), "Law schedule differs"
        log, bad, count = drive(learner, rules, scene, row["changed"], MAX_ACTIONS, True)
        assert log == row["log"], "Lifetime did not reproduce"
        false_rules += bad
        written += count
        actions += len(row["log"])
        seen.add(needed(rules, targets, goals))
    restored = 0
    if arm == "baby" and condition == "stable":
        saved = (RESULTS / "checkpoints" / (path.name[:-8] + ".pkl")).read_bytes()
        restored = check_probes("end", saved)
    else:
        check_probes("end", pickle.dumps(learner))
    check_probes("after", pickle.dumps(learner))
    return dict(actions=actions, tasks=len(data["episodes"]) + len(data["probes"]),
                false_rules=int(false_rules), false_facts=false_facts(rules, learner.relations),
                rules_written=written, restored=restored)


def main():
    files = sorted(RESULTS.glob("*.json.gz"))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(check_file, files, chunksize=1))
    report = {key: sum(r[key] for r in rows) for key in rows[0]}
    report.update(files=len(files), passed=len(files) == 1296 and report["false_rules"] == 0
                  and report["false_facts"] == 0)
    (RESULTS / "verify.json").write_text(json.dumps(report, indent=1) + "\n")
    print(report)


if __name__ == "__main__":
    main()
