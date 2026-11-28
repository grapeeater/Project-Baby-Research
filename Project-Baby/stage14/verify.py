"""Check saved Stage XIV results. py -3.12 -m stage14.verify

Physics, shortest solutions, needed sets and the rule-write check come from stage11.verify, which
does not use env.Episode. For every lifetime: replay each logged action, regenerate each task,
check probe novelty, rerun the learner (comparing every newly written choice rule with the law in
force) and check every prerequisite fact.
"""
import gzip
import json
import pickle
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from stage11.env import MAX_ACTIONS
from stage11.verify import check_row, drive, needed
from stage12 import study as xii
from stage12.learner import Learner as Previous
from stage12.verify import false_facts
from stage13.learner import Learner as Unchanged
from stage14.learner import Testing
from stage14.study import arms, family

RESULTS = Path(__file__).resolve().parent / "results"


def make(arm):
    if arm == "previous":
        return Previous("baby")
    return Unchanged("baby") if arm == "unchanged" else Testing(arm)


def check_file(path):
    with gzip.open(path, "rt") as handle:
        data = json.load(handle)
    name, condition, seed, arm = (data[k] for k in ("family", "condition", "lifetime", "arm"))
    rules = family(name, seed)
    learner = make(arm)
    seen, false_rules, written, actions = set(), 0, 0, 0

    def check_probes(when, source):
        nonlocal actions
        rows = [p for p in data["probes"] if p["when"] == when]
        for row in rows:
            targets, goals = check_row(rules, row)
            scene = xii.probe_scene(rules, name, seed, row["kind"], row["index"], seen)
            assert (scene.targets, scene.goals) == (targets, goals), "Probe task differs"
            assert row["changed"] == (when == "after")
            if row["kind"] != "unaffected":
                assert needed(rules, targets, goals) not in seen, "Probe was not new"
            copy = make(arm) if arm == "blank" else pickle.loads(source)
            copy.frozen = True
            if isinstance(copy, Unchanged):
                assert copy.confident(scene) == row["confident"], "Stated confidence differs"
            log, _, _ = drive(copy, rules, scene, row["changed"], 0, False)
            assert log == row["log"], "Probe did not reproduce"
            actions += len(row["log"])
        return len(rows)

    def snapshot():
        if isinstance(learner, Unchanged):
            learner.relations.tier()
        else:
            learner.relations.hypotheses()
        return pickle.dumps(learner)

    for index, row in enumerate(data["episodes"]):
        if condition == "change" and index == 90:
            check_probes("before", snapshot())
        targets, goals = check_row(rules, row)
        scene = xii.training_scene(rules, name, seed, index)
        assert (scene.targets, scene.goals) == (targets, goals), "Training task differs"
        assert row["changed"] == xii.changed_at(condition, index), "Law schedule differs"
        log, bad, count = drive(learner, rules, scene, row["changed"], MAX_ACTIONS, True)
        assert log == row["log"], "Lifetime did not reproduce"
        false_rules += bad
        written += count
        actions += len(row["log"])
        seen.add(needed(rules, targets, goals))
    restored = 0
    if arm == "baby" and condition == "stable":
        restored = check_probes(
            "end", (RESULTS / "checkpoints" / (path.name[:-8] + ".pkl")).read_bytes())
    elif data["probes"]:
        check_probes("end", snapshot())
        check_probes("after", snapshot())
    return dict(actions=actions, tasks=len(data["episodes"]) + len(data["probes"]),
                false_rules=int(false_rules), false_facts=false_facts(rules, learner.relations),
                rules_written=written, restored=restored)


def main():
    files = sorted(RESULTS.glob("*.json.gz"))
    expected = sum(len(arms(n, c)) for n in {p.name.split("-")[0] for p in files}
                   for c in xii.CONDITIONS) * 12
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(check_file, files, chunksize=1))
    report = {key: sum(r[key] for r in rows) for key in rows[0]}
    report.update(files=len(files), expected=expected,
                  passed=len(files) == expected and report["false_rules"] == 0
                  and report["false_facts"] == 0)
    (RESULTS / "verify.json").write_text(json.dumps(report, indent=1) + "\n")
    print(report)


if __name__ == "__main__":
    main()
