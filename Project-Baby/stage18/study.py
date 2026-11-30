"""Stage XVIII registered run. The rules are in PROTOCOL.md.

py -3.12 -m stage18.study final       once, after the worlds and eligibility.json are committed
py -3.12 -m stage18.study replay      checks the saved record against the worlds, without any learner
py -3.12 -m stage18.study rehearse <dir>    the same code on used worlds (development)
"""
import gzip
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from stage17 import tasks
from stage17.devlocks import locked
from stage17.world import Episode, shortest
from stage18 import eligibility, measure, stress
from stage18.run import TRANSFER, Transfer, Truth, ceiling, lifetime, probe_scenes, scene_for

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORKERS = 8
SAMPLED = 12
STRESS_SEEDS = 2        # seeds per set for the reported misfiling schedules
SINGLE_SEEDS = 3        # seeds per world for the reported single-world comparison
ARMS = ("new", "previous", "wiped", "truth")
FROZEN = ("stage18", "stage17", "stage16b", "stage16", "stage15b", "stage15", "stage14",
          "stage13", "stage12", "stage11", "accounting.py")


def world(source, name, seed):
    """One world: a sealed fresh one, or (rehearsal only) a used one with a development lock."""
    if source == "used":
        return locked(name, 72001 + (seed % 2))
    return eligibility.load(name)(seed)


def worlds_for(source, names, seed):
    made = [world(source, n, seed) for n in names]
    return made[:3] + [Transfer(made[0], made[3])]


def labels_for(names):
    return list(names[:3]) + [f"{names[0]}+{names[3]}"]


def run(task):
    source, names, seed, arm = task
    worlds, labels = worlds_for(source, names, seed), labels_for(names)
    if arm == "truth":
        return ceiling(worlds, labels, seed)
    return lifetime(worlds, labels, seed, arm)


def run_stress(task):
    source, names, seed, kind = task
    return stress.misfiling(worlds_for(source, names, seed), labels_for(names), seed, kind)


def run_single(task):
    source, name, seed = task
    return stress.single_world(world(source, name, seed), name, seed)


def judge(sets, rows):
    summary = measure.summarize(rows)
    checks = dict(P0_enough_new_sets=len(sets) >= eligibility.MIN_SETS, **measure.checks(summary))
    return summary, checks


def evaluate(source, sets, seeds, out, commit):
    work = [(source, names, seed, arm) for names, seed, arm in product(sets, seeds, ARMS)]
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        rows = list(pool.map(run, work, chunksize=1))
        picked = list(range(0, len(work), max(1, len(work) // SAMPLED)))[:SAMPLED]
        again = list(pool.map(run, [work[i] for i in picked], chunksize=1))
        stressed = list(pool.map(run_stress, [
            (source, names, seed, kind) for names, seed, kind
            in product(sets, seeds[:STRESS_SEEDS], stress.SCHEDULES)], chunksize=1))
        used = sorted({name for names in sets for name in names})
        alone = list(pool.map(run_single, [
            (source, name, seed) for name, seed in product(used, seeds[:SINGLE_SEEDS])]))

    def comparable(row):
        return json.dumps(dict(row, bytes=0), sort_keys=True)

    reproduced = all(comparable(rows[i]) == comparable(b) for i, b in zip(picked, again))
    judged, checks = judge(sets, rows)
    checks["P8_reproduced"] = reproduced
    summary = dict(
        commit=commit, sets=sets, seeds=list(seeds), reproduced=reproduced, **judged,
        checks=checks, passed=all(checks.values()),
        original_transfer_target_met=measure.transfer_original(judged["transfer"]),
        reported_not_judged=dict(
            misfiling=stress.misfiling_summary(stressed),
            single_world=dict(
                lifetimes=len(alone),
                with_a_different_learning_action=sum(
                    r["first_different_task"] is not None for r in alone),
                with_different_facts=sum(not r["same_facts"] for r in alone),
                different_questions=sum(r["different_questions"] for r in alone),
                with_more_than_one_memory=sum(r["memories"] > 1 for r in alone))))
    out.mkdir(exist_ok=True)
    with gzip.open(out / "final-1.json.gz", "wt") as handle:
        json.dump(dict(source=source, summary=summary, rows=rows, stress=stressed,
                       single=alone), handle)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def sealed_unchanged(record):
    for name, entry in record["worlds"].items():
        text = (HERE / "sealed" / f"{name}.py").read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(text).hexdigest() != entry["sha256"]:
            raise SystemExit(f"{name} differs from the file eligibility was recorded for")


def final():
    dirty = git("status", "--porcelain", "--", *FROZEN, ":!stage18/dev", ":!stage17/dev",
                ":!stage17/audit", ":!stage16/dev", ":!stage15b/dev")
    if dirty:
        raise SystemExit("Commit before the final run:\n" + dirty)
    head = git("rev-parse", "HEAD")
    record = json.loads((HERE / "eligibility.json").read_text())
    sealed_unchanged(record)
    sets = [tuple(s) for s in record["sets"]]                   # fixed before any run
    if len(sets) < eligibility.MIN_SETS:
        raise SystemExit("Too few usable sets: no run (PROTOCOL.md, fallback F1)")
    out = HERE / "results"
    out.mkdir()                                                 # the final run happens once
    evaluate("sealed", sets, eligibility.seeds_for(len(sets)), out, head)


# ---- replay ----------------------------------------------------------------------------
def play(rules, scene, log):
    """Run logged actions through the world. (every outcome as logged, success)"""
    episode = Episode(rules, scene)
    right = True
    for target, choice, advanced in log:
        right &= int(episode.step((target, choice))[0]) == advanced
    return right, int(episode.solved() and len(log) <= shortest(rules, scene) + 2)


def false_written(truth, memory):
    """Untrue facts among a memory's stored facts, from the plain lists in the record."""
    bad = 0
    for kind in ("relations", "locking"):
        stored, real = memory[kind], getattr(truth, kind)
        bad += len(set(stored["yes"]) - real) + len(set(stored["no"]) & real)
        bad += sum(not set(group) & real for group in stored["some"])
    for context in memory["choices"]:
        bad += sum(not mask >> truth.right[step, tuple(attrs)] & 1 for step, attrs, mask in context)
    return bad


class Check:
    def __init__(self):
        self.actions = self.questions = self.wrong = 0

    def exam(self, rules, scenes, share, logs):
        solved = 0
        for scene, log in zip(scenes, logs):
            right, success = play(rules, scene, log)
            self.wrong += not right
            self.questions += 1
            solved += success
        self.wrong += len(logs) != len(scenes) or abs(solved / len(scenes) - share) > 1e-9

    def curve(self, entry, rules, label, seed):
        scenes = probe_scenes(rules, label, seed, set())
        for k in range(TRANSFER + 1):
            for key, kind in (("curve", "carried"), ("curve_strict", "strict")):
                self.exam(rules, scenes, entry[key][k], entry["curve_logs"][k][kind])
        for index, log in enumerate(entry["curve_training"]):
            right, _ = play(rules, scene_for(rules, label, seed, "curve", index), log)
            self.wrong += not right
            self.actions += 1


def replay(directory):
    """Every logged learning task and examination question, run through the worlds again; every
    stored fact in the record checked against them; every row recomputed from the record."""
    with gzip.open(directory / "final-1.json.gz", "rt") as handle:
        record = json.load(handle)
    source, check, false_final = record["source"], Check(), 0
    if source == "sealed":
        sealed_unchanged(json.loads((HERE / "eligibility.json").read_text()))
    for row in record["rows"]:
        names, seed = tuple(row["sets"][:3]) + (row["sets"][3].split("+")[1],), row["seed"]
        worlds, labels = worlds_for(source, names, seed), labels_for(names)
        if row["arm"] == "truth":
            check.curve(row, worlds[3], labels[3], seed)
            continue
        first_seen, probes_a = set(), None
        for visit, entry in enumerate(row["visits"]):
            rules, label = worlds[entry["world"]], labels[entry["world"]]
            if visit == 3:
                for key, kind in (("probes_before", "carried"), ("probes_before_strict", "strict")):
                    check.exam(rules, probes_a, entry[key], entry["probes_before_logs"][kind])
            if visit == 4:
                check.curve(entry, rules, label, seed)
            for index, log in enumerate(entry["logs"]):
                scene = scene_for(rules, label, seed, visit, index)
                right, success = play(rules, scene, log)
                check.wrong += not right or success != entry["success"][index]
                check.actions += 1
                if visit == 0:
                    first_seen.add(tasks.key(rules, scene.targets, scene.goals[0]))
            if visit == 0:
                probes_a = probe_scenes(rules, label, seed, first_seen)
            for key, where in (("probes_after", 0), ("a_probes", 2)):
                if visit == where:
                    for share, kind in ((key, "carried"), (key + "_strict", "strict")):
                        check.exam(worlds[0], probes_a, entry[share], entry[key + "_logs"][kind])
        truths = [Truth(rules) for rules in worlds]
        if row["arm"] == "new":
            false_final += sum(min(false_written(t, m) for t in truths)
                               for m in row["final"]["working"])
    sets = [tuple(s) for s in record["summary"]["sets"]]
    judged, checks = judge(sets, record["rows"])
    checks["P8_reproduced"] = record["summary"]["reproduced"]

    def same(a, b):
        return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)

    agree = (checks == record["summary"]["checks"]
             and all(same(judged[k], record["summary"][k]) for k in judged))
    print(f"replayed {check.actions} learning tasks and {check.questions} examination questions:"
          f" {check.wrong} disagree")
    print(f"false facts in the new learner's memories at the end of each lifetime: {false_final}")
    print(f"rows recomputed from the record agree with the saved summary: {agree}")


if __name__ == "__main__":
    if sys.argv[1:] == ["final"]:
        final()
    elif sys.argv[1:] == ["replay"]:
        replay(HERE / "results")
    elif sys.argv[1:2] == ["replay"] and len(sys.argv) == 3:
        replay(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["rehearse"] and len(sys.argv) == 3:
        evaluate("used", [("alpha", "g1", "k1", "beta"), ("beta", "k3", "s2", "g7")],
                 (74001, 74002), Path(sys.argv[2]), "rehearsal")
    else:
        raise SystemExit(__doc__)
