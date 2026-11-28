"""Stage XII runs. The rules are in PROTOCOL.md.

py -3.12 -m stage12.study development 50001 50002 ...   (familiar families only)
py -3.12 -m stage12.study final                          after the code is committed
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
from itertools import product
from pathlib import Path
from random import Random

import numpy as np

from accounting import resident_bytes
from stage10.env import World
from stage11.env import MAX_ACTIONS, SLACK, TOP, Episode, build_scene, closure
from stage11.families import Alpha, Beta
from stage12.learner import ARMS, TUPLES, Choices, Learner, Relations, library_bytes, pair_id

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONDITIONS = ("stable", "change", "alternate")
LENGTH = dict(stable=150, change=180, alternate=180)
SWITCHES = (120, 130, 140, 150, 160, 170)
UNFAMILIAR = ("s1", "s2", "s3")
FAMILIAR = ("alpha", "beta", "toddler")
GRADED = UNFAMILIAR + FAMILIAR
DEVELOPMENT_FAMILIES = FAMILIAR + ("oldsealed",)
DEVELOPMENT = tuple(range(50001, 50013))
FINAL = tuple(range(60001, 60025))
PROBES = 20
WORKERS = 8
CODE = ("stage12/PROTOCOL.md", "stage12/__init__.py", "stage12/learner.py", "stage12/study.py",
        "stage12/verify.py", "stage12/test_stage12.py", "stage12/DEVELOPMENT.md",
        "stage12/sealed/__init__.py", "stage12/sealed/s1.py", "stage12/sealed/s2.py",
        "stage12/sealed/s3.py", "stage11/env.py", "stage11/families.py", "stage11/verify.py",
        "stage10/env.py", "accounting.py")


class Toddler:
    """Stage X bench worlds restated: shape and colour as the first two attributes."""
    def __init__(self, seed):
        self.world = World("bench", seed)

    def right(self, changed, step, attrs):
        return (self.world.b if changed else self.world.a).right(step, attrs[:2])

    def requires(self, target, other):
        law = self.world.a
        need = law.gate[target[law.gate_axis]]
        return need is not None and other[law.gate_axis] == need


def family(name, seed):
    if name == "toddler":
        return Toddler(seed)
    if name == "oldsealed":
        from stage11.sealed.family import Sealed
        return Sealed(seed)
    if name in UNFAMILIAR:
        return importlib.import_module("stage12.sealed." + name).Family(seed)
    return dict(alpha=Alpha, beta=Beta)[name](seed)


def changed_at(condition, episode):
    if condition == "stable":
        return False
    if condition == "change":
        return episode >= 90
    return episode >= 60 and (episode < 120 or (episode - 120) // 10 % 2 == 1)


def needed_set(rules, scene):
    return frozenset(scene.targets[i] for i in closure(rules, scene.targets, scene.goals))


def affected(rules, scene):
    return any(rules.right(False, s, t) != rules.right(True, s, t)
               for t in needed_set(rules, scene) for s in range(TOP))


def training_scene(rules, name, seed, index):
    rng = Random(f"xii-train/{name}/{seed}/{index}")
    for _ in range(40):
        scene = build_scene(rules, rng, rng.randrange(1, 4))
        if scene is not None:
            return scene
    raise RuntimeError(f"No training scene for {name} {seed} {index}")


def probe_scene(rules, name, seed, kind, index, seen):
    low, span = (2, 2) if name == "toddler" else (3, 3)
    for attempt in range(3000):
        rng = Random(f"xii-probe/{name}/{seed}/{kind}/{index}/{attempt}")
        if kind == "unaffected":
            scene = build_scene(rules, rng, rng.randrange(1, 4))
            if scene and not affected(rules, scene):
                return scene
        else:
            depth = low + (index + attempt // 400) % span
            scene = build_scene(rules, rng, depth, trap=kind == "trap")
            if scene and needed_set(rules, scene) not in seen:
                return scene
    raise RuntimeError(f"No {kind} probe for {name} {seed}")


def run_episode(learner, rules, scene, changed, limit):
    learner.start(scene)
    episode = Episode(rules, scene, changed)
    shortest = episode.shortest()
    log, false_rules, slowest = [], 0, 0.0
    for _ in range(limit or shortest + SLACK):
        before = tuple(episode.dials)
        clock = time.perf_counter()
        action = learner.choose(before)
        if action is None:
            break
        advanced = episode.step(action)
        learner.observe(before, action, advanced)
        slowest = max(slowest, time.perf_counter() - clock)
        log.append([action[0], action[1], int(advanced)])
        false_rules += sum(not mask >> rules.right(changed, step, attrs) & 1
                           for step, attrs, mask in learner.written)
        if episode.solved():
            break
    return dict(targets=scene.targets, goals=scene.goals, changed=changed,
                success=episode.solved() and len(log) <= shortest + SLACK,
                solved=episode.solved(), shortest=shortest, log=log,
                false_rules=int(false_rules), affected=affected(rules, scene),
                conflicts=learner.conflict_log, slowest_s=slowest)


def probe(learner, rules, name, seed, kind, changed, seen):
    learner.relations.hypotheses()      # so every copy starts from the same explanations
    rows = []
    for index in range(PROBES):
        copy = deepcopy(learner)
        copy.frozen = True
        if copy.arm == "blank":
            copy.relations, copy.contexts, copy.current = Relations(), [Choices()], 0
        scene = probe_scene(rules, name, seed, kind, index, seen)
        row = run_episode(copy, rules, scene, changed, 0)
        row.update(kind=kind, index=index, novel=needed_set(rules, scene) not in seen)
        rows.append(row)
    return rows


def false_facts(rules, relations):
    def required(pair):
        t, u = TUPLES[pair // 64], TUPLES[pair % 64]
        return t != u and rules.requires(t, u)

    return int(sum(required(p) for p in relations.no)
               + sum(not required(p) for p in relations.yes)
               + sum(not any(required(p) for p in group) for group in relations.some))


def run_lifetime(task):
    name, condition, seed, arm = task
    started = time.process_time()
    rules = family(name, seed)
    learner = Learner(arm)
    episodes, probes, seen, peak = [], [], set(), 0
    for index in range(LENGTH[condition]):
        if condition == "change" and index == 90:
            probes += [dict(r, when="before") for r in
                       probe(learner, rules, name, seed, "unaffected", False, seen)]
        scene = training_scene(rules, name, seed, index)
        row = run_episode(learner, rules, scene, changed_at(condition, index), MAX_ACTIONS)
        row["index"] = index
        episodes.append(row)
        seen.add(needed_set(rules, scene))
        if index % 15 == 14:
            peak = max(peak, resident_bytes(learner) + library_bytes())
    if condition == "stable":
        for kind in ("compose", "trap"):
            probes += [dict(r, when="end") for r in
                       probe(learner, rules, name, seed, kind, False, seen)]
    if condition == "change":
        probes += [dict(r, when="after") for r in
                   probe(learner, rules, name, seed, "unaffected", True, seen)]
    relations = learner.relations
    return task, dict(
        family=name, condition=condition, lifetime=seed, arm=arm, episodes=episodes,
        probes=probes, peak_bytes=peak, false_facts=false_facts(rules, relations),
        explanations=dict(built=relations.built, widest=relations.widest,
                          surviving=len(relations.hypotheses()), proven=len(relations.yes)),
        stats=learner.stats, contexts=len(learner.contexts),
        cpu_s=time.process_time() - started,
        checkpoint=pickle.dumps(learner) if arm == "baby" else None)


def bootstrap(values):
    values = np.asarray(values, dtype=float)
    picks = np.random.default_rng(80_000).integers(0, len(values), (10_000, len(values)))
    low, high = np.percentile(values[picks].mean(1), [2.5, 97.5])
    return dict(mean=float(values.mean()), low=float(low), high=float(high))


def share(flags):
    flags = list(flags)
    return float(np.mean(flags)) if flags else 0.0


def summarize(results, names, lifetimes):
    unfamiliar = [n for n in names if n in UNFAMILIAR or n == "oldsealed"]
    familiar = [n for n in names if n in FAMILIAR]

    def episodes(name, condition, arm, L):
        return results[name, condition, L, arm]["episodes"]

    def switches(name, arm):
        outcomes = []
        for L in lifetimes:
            rows = episodes(name, "alternate", arm, L)
            for s in SWITCHES:
                hit = [r for r in rows[s:s + 10] if r["affected"]][:3]
                if hit:
                    outcomes.append(any(r["success"] for r in hit))
        return dict(rate=share(outcomes), switches=len(outcomes))

    def affected_failures(name, arm, L):
        return sum(r["affected"] and not r["success"]
                   for r in episodes(name, "alternate", arm, L)[120:180])

    cells = {}
    for arm, name in product(ARMS, names):
        for kind, when in (("compose", "end"), ("trap", "end"), ("unaffected", "before"),
                           ("unaffected", "after")):
            condition = "stable" if when == "end" else "change"
            cells[f"{arm}/{name}/{kind}" + ("" if when == "end" else f"_{when}")] = bootstrap(
                [share(p["success"] for p in results[name, condition, L, arm]["probes"]
                       if p["kind"] == kind and p["when"] == when) for L in lifetimes])
        cells[f"{arm}/{name}/affected_late"] = share(
            r["success"] for L in lifetimes for r in episodes(name, "change", arm, L)[150:180]
            if r["affected"])
        cells[f"{arm}/{name}/returning"] = switches(name, arm)
        cells[f"{arm}/{name}/affected_failures"] = share(
            affected_failures(name, arm, L) for L in lifetimes)

    def probes(group):
        return [f"{n}/{k}" for n in group for k in ("compose", "trap")]

    pooled = share(cells[f"baby/{c}"]["mean"] for c in probes(unfamiliar))
    late = share(r["success"] for n in unfamiliar for L in lifetimes
                 for r in episodes(n, "change", "baby", L)[150:180] if r["affected"])
    difference = bootstrap([share(affected_failures(n, "conventional", L)
                                  - affected_failures(n, "baby", L) for n in names)
                            for L in lifetimes])
    base = share(cells[f"baby/{n}/affected_failures"] for n in names)
    without = share(cells[f"conventional/{n}/affected_failures"] for n in names)
    every = [r for v in results.values() for r in v["episodes"] + v["probes"]]
    false_rules = sum(r["false_rules"] for r in every)
    facts = sum(v["false_facts"] for v in results.values())
    invalid = [c for c in probes(unfamiliar + familiar) if cells[f"blank/{c}"]["mean"] >= 0.5]
    novel = all(p["novel"] for v in results.values() for p in v["probes"]
                if p["kind"] != "unaffected")
    peak = max(v["peak_bytes"] for v in results.values())
    gates = dict(
        G1=dict(pooled=pooled, passed=bool(unfamiliar and pooled >= 0.85 and all(
            cells[f"baby/{c}"]["low"] >= 0.80 for c in probes(unfamiliar)))),
        G2=dict(values={c: cells[f"baby/{c}"]["mean"] for c in probes(familiar)},
                passed=all(cells[f"baby/{c}"]["mean"] >= 0.85 for c in probes(familiar))),
        G3=dict(pooled=late, values={n: cells[f"baby/{n}/affected_late"] for n in unfamiliar},
                passed=bool(late >= 0.85 and all(cells[f"baby/{n}/affected_late"] >= 0.80
                                                 for n in unfamiliar))),
        G4=dict(values={n: cells[f"baby/{n}/unaffected_after"]["mean"] for n in unfamiliar},
                passed=all(cells[f"baby/{n}/unaffected_after"]["mean"] >= 0.85
                           for n in unfamiliar)),
        G5=dict(values={n: cells[f"baby/{n}/returning"] for n in names},
                passed=all(cells[f"baby/{n}/returning"]["rate"] >= 0.80 for n in names)),
        G6=dict(baby=base, conventional=without, difference=difference,
                passed=bool(difference["low"] > 0 and without >= 1.10 * base)),
        G7=dict(false_rules=false_rules, false_facts=facts,
                passed=bool(false_rules == 0 and facts == 0)),
        G8_partial=dict(invalid=invalid, probes_novel=novel, peak_bytes=peak,
                        passed=bool(not invalid and novel and peak < 16_000_000)),
    )
    built = {n: {k: share(results[n, "stable", L, "baby"]["explanations"][k] for L in lifetimes)
                 for k in ("built", "widest", "surviving", "proven")} for n in names}
    return dict(cells=cells, gates=gates, explanations=built,
                slowest_s=max(r["slowest_s"] for r in every),
                cpu_s=sum(v["cpu_s"] for v in results.values()))


def run(names, lifetimes, pool):
    return dict(pool.map(run_lifetime, list(product(names, CONDITIONS, lifetimes, ARMS)),
                         chunksize=1))


def show(summary):
    for key, v in summary["cells"].items():
        if key.startswith("baby/") or key.startswith("conventional/") and "returning" in key:
            print(f"{key:36}", f"{v['mean']:.3f} [{v['low']:.3f}]" if isinstance(v, dict)
                  and "mean" in v else v)
    for name, gate in summary["gates"].items():
        print(name, "pass" if gate["passed"] else "FAIL",
              {k: v for k, v in gate.items() if k not in ("passed", "values")})
    print("explanations", summary["explanations"])
    print("slowest_s", summary["slowest_s"], "cpu_s", summary["cpu_s"])


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def final(pool):
    git("ls-files", "--error-unmatch", "--", *CODE)
    dirty = git("status", "--porcelain", "--", *CODE)
    if dirty:
        raise SystemExit("Commit before the final run:\n" + dirty)
    head = git("rev-parse", "HEAD")
    out = HERE / "results"
    out.mkdir(exist_ok=False)
    (out / "checkpoints").mkdir()
    started = time.time()
    results = run(GRADED, FINAL, pool)
    for (name, condition, seed, arm), data in results.items():
        stem = f"{name}-{condition}-{seed}-{arm}"
        if data["checkpoint"] is not None:
            (out / "checkpoints" / (stem + ".pkl")).write_bytes(data["checkpoint"])
        with gzip.open(out / (stem + ".json.gz"), "xt") as handle:
            json.dump({k: v for k, v in data.items() if k != "checkpoint"}, handle)
    summary = summarize(results, GRADED, FINAL)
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
                raise SystemExit("Give development lifetimes 50001-50012")
            show(summarize(run(DEVELOPMENT_FAMILIES, seeds, executor),
                           DEVELOPMENT_FAMILIES, seeds))
        else:
            raise SystemExit("usage: py -3.12 -m stage12.study development SEEDS | final")
