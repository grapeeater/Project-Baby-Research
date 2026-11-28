"""Stage XIV runs. The rules are in PROTOCOL.md.

py -3.12 -m stage14.study development 70001 70002 ...   (used families only)
py -3.12 -m stage14.study final                          after the code is committed
"""
import gzip
import importlib
import json
import pickle
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path

import numpy as np

from accounting import resident_bytes
from stage12 import study as xii
from stage12.learner import Learner as Previous, TUPLES, Choices, Relations, library, library_bytes
from stage13.learner import Learner as Unchanged, Tiered, induce, term_bytes
from stage14.learner import Testing as Learner

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FRESH = tuple(f"g{i}" for i in range(1, 9))
FAMILIAR = ("alpha", "beta", "toddler")
REPORTED = ("s2",)
DEVELOPMENT_FAMILIES = FAMILIAR + ("s1", "s2", "s3", "oldsealed")
DEVELOPMENT = tuple(range(71001, 71013))
FINAL = tuple(range(90001, 90013))
CONDITIONS = xii.CONDITIONS
LENGTH, SWITCHES, MAX_ACTIONS = xii.LENGTH, xii.SWITCHES, xii.MAX_ACTIONS
PROBES, WORKERS = 20, 8
CODE = ("stage14/PROTOCOL.md", "stage14/__init__.py", "stage14/learner.py", "stage14/study.py",
        "stage14/verify.py", "stage14/test_stage14.py", "stage14/sealed",
        "stage13/learner.py", "stage12/learner.py", "stage12/study.py", "stage11/env.py",
        "stage11/families.py", "stage11/verify.py", "stage10/env.py", "accounting.py")


def family(name, seed):
    if name in FRESH:
        return importlib.import_module("stage14.sealed." + name).Family(seed)
    return xii.family(name, seed)


def arms(name, condition):
    out = ["baby"]
    if condition == "stable":
        out.append("blank")
        if name in FRESH:
            out.append("previous")
        if name in FRESH + FAMILIAR:
            out.append("unchanged")
    if condition == "alternate":
        out.append("conventional")
    return out


def reach(task):
    """Is the true prerequisite rule expressible? Checker given every pair's truth."""
    name, seed = task
    rules = family(name, seed)
    truth = np.array([t != u and rules.requires(t, u) for t in TUPLES for u in TUPLES])
    diagonal = np.arange(64) * 65
    yes = np.flatnonzero(truth)
    no = np.setdiff1d(np.flatnonzero(~truth), diagonal)
    literals = np.unpackbits(library()[0], axis=1).astype(bool)
    covering = literals[literals[:, yes].all(1)]
    wrong = covering[:, no]
    first = bool((~wrong.any(1)).any())
    if not first and len(wrong):
        matrix = wrong.astype(np.float32)
        first = bool(((matrix @ matrix.T) == 0).any())
    if not first:
        relations = Relations()
        relations.yes, relations.no = set(yes.tolist()), set(no.tolist())
        first = bool(relations.lookups())
    second = bool(len(induce(yes, no)[0]))
    return task, dict(previous=first, current=first or second)


def probe(learner, rules, name, seed, kind, changed, seen):
    if isinstance(learner, Unchanged):
        learner.relations.tier()
    else:
        learner.relations.hypotheses()
    rows = []
    for index in range(PROBES):
        copy = deepcopy(learner)
        copy.frozen = True
        if copy.arm == "blank":
            copy.relations, copy.contexts, copy.current = Tiered(), [Choices()], 0
        scene = xii.probe_scene(rules, name, seed, kind, index, seen)
        confident = copy.confident(scene) if isinstance(copy, Unchanged) else None
        row = xii.run_episode(copy, rules, scene, changed, 0)
        row.update(kind=kind, index=index, confident=confident,
                   novel=xii.needed_set(rules, scene) not in seen)
        rows.append(row)
    return rows


def run_lifetime(task):
    name, condition, seed, arm = task
    started = time.process_time()
    rules = family(name, seed)
    learner = (Previous("baby") if arm == "previous"
               else Unchanged("baby") if arm == "unchanged" else Learner(arm))
    episodes, probes, seen, peak = [], [], set(), 0
    for index in range(LENGTH[condition]):
        if condition == "change" and index == 90:
            probes += [dict(r, when="before") for r in
                       probe(learner, rules, name, seed, "unaffected", False, seen)]
        scene = xii.training_scene(rules, name, seed, index)
        row = xii.run_episode(learner, rules, scene, xii.changed_at(condition, index),
                              MAX_ACTIONS)
        row["index"] = index
        episodes.append(row)
        seen.add(xii.needed_set(rules, scene))
        if index % 15 == 14:
            peak = max(peak, resident_bytes(learner) + library_bytes() + term_bytes())
    if condition == "stable":
        for kind in ("compose", "trap"):
            probes += [dict(r, when="end") for r in
                       probe(learner, rules, name, seed, kind, False, seen)]
    if condition == "change":
        probes += [dict(r, when="after") for r in
                   probe(learner, rules, name, seed, "unaffected", True, seen)]
    return task, dict(
        family=name, condition=condition, lifetime=seed, arm=arm, episodes=episodes,
        probes=probes, peak_bytes=peak, false_facts=xii.false_facts(rules, learner.relations),
        proven=len(learner.relations.yes), deepened=getattr(learner.relations, "deepened", 0),
        tier=learner.relations.tier() if isinstance(learner, Unchanged) else None,
        cpu_s=time.process_time() - started,
        checkpoint=pickle.dumps(learner) if arm == "baby" else None)


def share(values):
    values = list(values)
    return float(np.mean(values)) if values else 0.0


def summarize(results, reachability, names, lifetimes):
    fresh = [n for n in names if n in FRESH]
    familiar = [n for n in names if n in FAMILIAR]

    def reachable(n, which):
        return all(reachability[n, L][which] for L in lifetimes)

    good = [n for n in fresh if reachable(n, "current")]
    beyond = [n for n in good if not reachable(n, "previous")]
    unreachable = [n for n in fresh if n not in good]

    def rows(n, condition, arm, L, what="probes"):
        return results[n, condition, L, arm][what]

    def probes(n, arm, L, kind=None):
        return [p for p in rows(n, "stable", arm, L) if kind in (None, p["kind"])]

    def cell(n, arm="baby", kind=None):
        return share(share(p["success"] for p in probes(n, arm, L, kind)) for L in lifetimes)

    def affected_late(group):
        return share(r["success"] for n in group for L in lifetimes
                     for r in rows(n, "change", "baby", L, "episodes")[150:180] if r["affected"])

    def returning(group):
        out = []
        for n in group:
            for L in lifetimes:
                episodes = rows(n, "alternate", "baby", L, "episodes")
                for s in SWITCHES:
                    hit = [r for r in episodes[s:s + 10] if r["affected"]][:3]
                    if hit:
                        out.append(any(r["success"] for r in hit))
        return share(out)

    def failures(n, arm, L):
        return sum(r["affected"] and not r["success"]
                   for r in rows(n, "alternate", arm, L, "episodes")[120:180])

    def spoken(group):
        every = [p for n in group for L in lifetimes for p in probes(n, "baby", L)]
        sure = [p for p in every if p["confident"]]
        return dict(probes=len(every), confident=len(sure) / len(every) if every else 0.0,
                    success_when_confident=share(p["success"] for p in sure) if sure else None,
                    success_when_unsure=share(p["success"] for p in every
                                              if not p["confident"]) if len(sure) < len(every)
                    else None)

    table = {n: dict(
        reach_previous=reachable(n, "previous") if n in fresh + list(REPORTED) else None,
        reach_current=reachable(n, "current") if n in fresh + list(REPORTED) else None,
        compose=cell(n, kind="compose"), trap=cell(n, kind="trap"),
        previous=cell(n, "previous") if n in fresh else None,
        unchanged=cell(n, "unchanged") if n in fresh + familiar else None,
        affected_late=affected_late([n]), returning=returning([n]),
        unaffected_after=share(p["success"] for L in lifetimes
                               for p in rows(n, "change", "baby", L) if p["when"] == "after"),
        speech=spoken([n])) for n in names}

    h2 = share(cell(n) for n in good)
    gain = xii.bootstrap(
        [share(share(p["success"] for p in probes(n, "baby", L))
               - share(p["success"] for p in probes(n, "previous", L)) for n in beyond)
         for L in lifetimes])
    graded = good + unreachable + familiar
    difference = xii.bootstrap([share(failures(n, "conventional", L) - failures(n, "baby", L)
                                      for n in graded) for L in lifetimes])
    base = share(share(failures(n, "baby", L) for L in lifetimes) for n in graded)
    without = share(share(failures(n, "conventional", L) for L in lifetimes) for n in graded)
    unaffected = share(table[n]["unaffected_after"] for n in good)
    solid = spoken(good + familiar)
    doubtful = spoken(unreachable) if unreachable else None
    every = [r for v in results.values() for r in v["episodes"] + v["probes"]]
    false_rules = sum(r["false_rules"] for r in every)
    facts = sum(v["false_facts"] for v in results.values())
    invalid = [f"{n}/{k}" for n in good + familiar for k in ("compose", "trap")
               if cell(n, "blank", k) >= 0.5]
    novel = all(p["novel"] for v in results.values() for p in v["probes"]
                if p["kind"] != "unaffected")
    peak = max(v["peak_bytes"] for v in results.values())
    gates = dict(
        H1=dict(reachable=good, beyond_previous=beyond,
                passed=len(good) >= 5 and len(beyond) >= 1),
        H2=dict(pooled=h2, values={n: cell(n) for n in good},
                passed=bool(good and h2 >= 0.85 and all(cell(n) >= 0.75 for n in good))),
        H3=dict(gain=gain, passed=bool(beyond and gain["mean"] >= 0.20 and gain["low"] > 0)),
        H4=dict(affected_late=affected_late(good), unaffected_after=unaffected,
                returning=returning(good),
                passed=bool(good and affected_late(good) >= 0.85 and unaffected >= 0.85
                            and returning(good) >= 0.80)),
        H5=dict(values={n: {k: table[n][k] for k in
                            ("compose", "trap", "affected_late", "returning")} for n in familiar},
                baby_failures=base, conventional_failures=without, difference=difference,
                passed=bool(all(table[n]["compose"] >= 0.95 and table[n]["trap"] >= 0.95
                                and table[n]["affected_late"] >= 0.90
                                and table[n]["returning"] >= 0.80 for n in familiar)
                            and difference["low"] > 0 and without >= 1.10 * base)),
        H6=dict(**solid, passed=bool(solid["confident"] >= 0.80
                                     and (solid["success_when_confident"] or 0) >= 0.90)),
        H7=dict(unreachable=unreachable, speech=doubtful,
                passed=bool(not doubtful or doubtful["success_when_confident"] is None
                            or doubtful["success_when_confident"] >= 0.85)),
        H8=dict(false_rules=false_rules, false_facts=facts,
                passed=bool(false_rules == 0 and facts == 0)),
        H9_partial=dict(invalid=invalid, probes_novel=novel, peak_bytes=peak,
                        passed=bool(not invalid and novel and peak < 16_000_000)),
    )
    return dict(families=table, gates=gates, cpu_s=sum(v["cpu_s"] for v in results.values()),
                slowest_s=max(r["slowest_s"] for r in every))


def run(names, lifetimes, pool):
    tasks = [(n, c, L, a) for n in names for c in CONDITIONS for L in lifetimes
             for a in arms(n, c)]
    results = dict(pool.map(run_lifetime, tasks, chunksize=1))
    checked = [(n, L) for n in names for L in lifetimes]
    return results, dict(pool.map(reach, checked, chunksize=1))


def show(summary):
    for name, row in summary["families"].items():
        print(f"{name:10}", json.dumps({k: (round(v, 3) if isinstance(v, float) else v)
                                        for k, v in row.items() if k != "speech"}),
              "confident", round(row["speech"]["confident"], 3),
              "right-when-confident", row["speech"]["success_when_confident"])
    for name, gate in summary["gates"].items():
        print(name, "pass" if gate["passed"] else "FAIL",
              {k: v for k, v in gate.items() if k not in ("passed", "values")})
    print("cpu_s", summary["cpu_s"], "slowest_s", summary["slowest_s"])


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def final(pool):
    git("ls-files", "--error-unmatch", "--", *[p for p in CODE if p != "stage14/sealed"])
    dirty = git("status", "--porcelain", "--", *CODE)
    if dirty:
        raise SystemExit("Commit before the final run:\n" + dirty)
    head = git("rev-parse", "HEAD")
    out = HERE / "results"
    out.mkdir(exist_ok=False)
    (out / "checkpoints").mkdir()
    started = time.time()
    names = FRESH + FAMILIAR + REPORTED
    results, reachability = run(names, FINAL, pool)
    for (name, condition, seed, arm), data in results.items():
        stem = f"{name}-{condition}-{seed}-{arm}"
        if data["checkpoint"] is not None:
            (out / "checkpoints" / (stem + ".pkl")).write_bytes(data["checkpoint"])
        with gzip.open(out / (stem + ".json.gz"), "xt") as handle:
            json.dump({k: v for k, v in data.items() if k != "checkpoint"}, handle)
    summary = summarize(results, reachability, names, FINAL)
    summary["reachability"] = {f"{n}/{L}": v for (n, L), v in reachability.items()}
    summary.update(commit=head, seconds=time.time() - started)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    show(summary)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    with ProcessPoolExecutor(max_workers=WORKERS) as executor:
        if mode == "final":
            final(executor)
        elif mode == "development":
            seeds = tuple(int(s) for s in sys.argv[2:])
            if not seeds or not set(seeds) <= set(DEVELOPMENT):
                raise SystemExit("Give development lifetimes 70001-70012")
            results, reachability = run(DEVELOPMENT_FAMILIES, seeds, executor)
            show(summarize(results, reachability, DEVELOPMENT_FAMILIES, seeds))
        else:
            raise SystemExit("usage: py -3.12 -m stage14.study development SEEDS | final")
