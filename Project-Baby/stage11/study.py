"""Stage XI runs. The rules are in PROTOCOL.md.

py -3.12 -m stage11.study development 30001 30002 ...     (alpha and beta only)
py -3.12 -m stage11.study final                            after the code is committed
"""
import gzip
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
from stage11.env import MAX_ACTIONS, SLACK, TOP, TUPLES, Episode, build_scene, closure
from stage11.families import Alpha, Beta
from stage11.learner import ARMS, Choices, Learner, Relations, pair_bit, space

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONDITIONS = ("stable", "change", "alternate")
LENGTH = dict(stable=150, change=180, alternate=180)
SWITCHES = (120, 130, 140, 150, 160, 170)
DEVELOPMENT = tuple(range(30001, 30013))
FINAL = tuple(range(40001, 40025))
PROBES = 20
WORKERS = 8
CODE = ("stage11/PROTOCOL.md", "stage11/AMENDMENT.md", "stage11/DEVELOPMENT.md", "stage11/__init__.py", "stage11/env.py", "stage11/families.py",
        "stage11/learner.py", "stage11/study.py", "stage11/verify.py",
        "stage11/test_stage11.py", "stage11/sealed/__init__.py", "stage11/sealed/family.py",
        "accounting.py")


def family_class(name):
    if name == "sealed":
        from stage11.sealed.family import Sealed
        return Sealed
    return dict(alpha=Alpha, beta=Beta)[name]


def changed_at(condition, episode):
    """True when law B is in force."""
    if condition == "stable":
        return False
    if condition == "change":
        return episode >= 90
    if episode < 60:
        return False
    if episode < 120:
        return True
    return (episode - 120) // 10 % 2 == 1


def training_scene(family, name, seed, index):
    rng = Random(f"train/{name}/{seed}/{index}")
    for _ in range(20):
        scene = build_scene(family, rng, rng.randrange(1, 4))
        if scene is not None:
            return scene
    raise RuntimeError(f"No training scene for {name} {seed} {index}")


def needed_set(family, scene):
    return frozenset(scene.targets[i] for i in closure(family, scene.targets, scene.goals))


def probe_scene(family, name, seed, kind, index, seen):
    """compose/trap: 3-5 linked targets never needed together in training.
    unaffected: no needed target has a changed choice."""
    for attempt in range(2000):
        rng = Random(f"probe/{name}/{seed}/{kind}/{index}/{attempt}")
        if kind == "unaffected":
            scene = build_scene(family, rng, rng.randrange(1, 4))
            if scene and all(family.right(False, s, t) == family.right(True, s, t)
                             for s in range(TOP) for t in needed_set(family, scene)):
                return scene
        else:
            depth = 3 + (index + attempt // 400) % 3
            scene = build_scene(family, rng, depth, trap=kind == "trap")
            if scene and needed_set(family, scene) not in seen:
                return scene
    raise RuntimeError(f"No {kind} probe for {name} {seed}")


def run_episode(learner, family, scene, changed, limit):
    learner.start(scene)
    episode = Episode(family, scene, changed)
    shortest = episode.shortest()
    log, false_rules, slowest = [], 0, 0.0
    for _ in range(limit or shortest + SLACK):
        before = tuple(episode.dials)
        clock = time.perf_counter()
        action = learner.choose(before)
        slowest = max(slowest, time.perf_counter() - clock)
        if action is None:
            break
        advanced = episode.step(action)
        learner.observe(before, action, advanced)
        log.append([action[0], action[1], int(advanced)])
        if not learner.frozen:            # every rule just written must allow the truth
            false_rules += sum(not mask >> family.right(changed, step, attrs) & 1
                               for step, attrs, mask in learner.written)
        if episode.solved():
            break
    return dict(targets=scene.targets, goals=scene.goals, changed=changed,
                success=episode.solved() and len(log) <= shortest + SLACK,
                solved=episode.solved(), shortest=shortest, log=log, false_rules=false_rules,
                conflicts=learner.conflict_log, slowest_decision_s=slowest)


def probe(learner, family, name, seed, kind, changed, seen):
    rows = []
    for index in range(PROBES):
        copy = deepcopy(learner)
        copy.frozen = True
        if copy.arm == "blank":
            copy.relations, copy.contexts = Relations(), [Choices()]
            copy.belief, copy.current = [1.0], 0
        scene = probe_scene(family, name, seed, kind, index, seen)
        row = run_episode(copy, family, scene, changed, 0)
        row.update(kind=kind, index=index, novel=needed_set(family, scene) not in seen)
        rows.append(row)
    return rows


def false_relations(family, relations):
    bad = 0
    for t in TUPLES:
        for u in TUPLES:
            bit = pair_bit(t, u)
            if t != u:
                bad += bool(relations.yes & bit) and not family.requires(t, u)
                bad += bool(relations.no & bit) and family.requires(t, u)
    return int(bad)


def run_lifetime(task):
    name, condition, seed, arm = task
    started = time.process_time()
    family = family_class(name)(seed)
    learner = Learner(arm)
    episodes, probes, seen, peak = [], [], set(), 0
    for index in range(LENGTH[condition]):
        if condition == "change" and index == 90:
            probes += [dict(r, when="before") for r in
                       probe(learner, family, name, seed, "unaffected", False, seen)]
        scene = training_scene(family, name, seed, index)
        new, current = learner.stats["new_contexts"], learner.current
        row = run_episode(learner, family, scene, changed_at(condition, index), MAX_ACTIONS)
        row.update(index=index, context_before=current, context_after=learner.current,
                   new_contexts=learner.stats["new_contexts"] - new,
                   contexts=len(learner.contexts))
        episodes.append(row)
        seen.add(needed_set(family, scene))
        if index % 10 == 9:
            peak = max(peak, resident_bytes(learner, space()))
    if condition == "stable":
        for kind in ("compose", "trap"):
            probes += [dict(r, when="end") for r in
                       probe(learner, family, name, seed, kind, False, seen)]
    if condition == "change":
        probes += [dict(r, when="after") for r in
                   probe(learner, family, name, seed, "unaffected", True, seen)]
    return task, dict(family=name, condition=condition, lifetime=seed, arm=arm,
                      episodes=episodes, probes=probes, peak_bytes=peak,
                      false_relations=false_relations(family, learner.relations),
                      stats=learner.stats, contexts=len(learner.contexts),
                      cpu_s=time.process_time() - started,
                      checkpoint=pickle.dumps(learner) if arm == "baby" else None)


def bootstrap(values):
    values = np.asarray(values, dtype=float)
    picks = np.random.default_rng(80_000).integers(0, len(values), (10_000, len(values)))
    low, high = np.percentile(values[picks].mean(1), [2.5, 97.5])
    return dict(mean=float(values.mean()), low=float(low), high=float(high))


def summarize(results, names, lifetimes):
    def probes(name, condition, arm, kind, when):
        return bootstrap([np.mean([p["success"] for p in results[name, condition, L, arm]["probes"]
                                   if p["kind"] == kind and p["when"] == when])
                          for L in lifetimes])

    def switch_rate(name, arm):
        wins = [any(results[name, "alternate", L, arm]["episodes"][s + k]["success"]
                    for k in range(3)) for L in lifetimes for s in SWITCHES]
        return sum(wins) / len(wins)

    def failures(name, arm, L):
        return sum(not e["success"] for e in
                   results[name, "alternate", L, arm]["episodes"][120:180])

    def memory_use(name):
        """Over the six later switches: how often memory changed, and how often by reuse."""
        changed = reused = total = 0
        for L in lifetimes:
            rows = results[name, "alternate", L, "baby"]["episodes"]
            for s in SWITCHES:
                created = sum(r["new_contexts"] for r in rows[s:s + 10])
                moved = created > 0 or rows[s + 9]["context_after"] != rows[s - 1]["context_after"]
                total += 1
                changed += moved
                reused += moved and not created
        return dict(switches=total, changed=changed / total,
                    reused=reused / changed if changed else 0.0)

    cells = {}
    for arm, name in product(ARMS, names):
        for kind in ("compose", "trap"):
            cells[f"{arm}/{name}/{kind}"] = probes(name, "stable", arm, kind, "end")
        for when in ("before", "after"):
            cells[f"{arm}/{name}/unaffected_{when}"] = probes(name, "change", arm,
                                                              "unaffected", when)
        cells[f"{arm}/{name}/switch_within_3"] = switch_rate(name, arm)
        cells[f"{arm}/{name}/alternate_failures"] = float(np.mean(
            [failures(name, arm, L) for L in lifetimes]))
        cells[f"{arm}/{name}/stable_last30"] = float(np.mean(
            [e["success"] for L in lifetimes
             for e in results[name, "stable", L, arm]["episodes"][-30:]]))

    composed = [f"{n}/{k}" for n in names for k in ("compose", "trap")]
    pooled = float(np.mean([cells[f"baby/{c}"]["mean"] for c in composed]))
    def versus(arm):
        return dict(
            baby_failures=float(np.mean([cells[f"baby/{n}/alternate_failures"] for n in names])),
            other_failures=float(np.mean([cells[f"{arm}/{n}/alternate_failures"] for n in names])),
            difference=bootstrap([sum(failures(n, arm, L) - failures(n, "baby", L)
                                      for n in names) / len(names) for L in lifetimes]))

    harm, belief = versus("conventional"), versus("ablated")
    use = {n: memory_use(n) for n in names}
    c5a = bool(harm["difference"]["low"] > 0
               and harm["other_failures"] >= 1.10 * harm["baby_failures"])
    c5b = all(u["changed"] >= 0.5 for u in use.values())
    c5c = all(u["reused"] >= 0.9 for u in use.values())
    invalid = [c for c in composed + [f"{n}/unaffected_after" for n in names]
               if cells[f"blank/{c}"]["mean"] >= 0.5]
    baby = [v for k, v in results.items() if k[3] == "baby"]
    rows = [r for v in baby for r in v["episodes"] + v["probes"]]
    false_rules = sum(r["false_rules"] for r in rows) + sum(v["false_relations"] for v in baby)
    novel = all(p["novel"] for v in results.values() for p in v["probes"]
                if p["kind"] != "unaffected")
    peak = max(v["peak_bytes"] for v in baby)
    sealed = [c for c in composed if c.startswith("sealed/")]
    gates = dict(
        C1=dict(pooled=pooled, passed=bool(pooled >= 0.85 and all(
            cells[f"baby/{c}"]["low"] >= 0.80 for c in composed))),
        C2=dict(values={n: cells[f"baby/{n}/unaffected_after"]["mean"] for n in names},
                passed=all(cells[f"baby/{n}/unaffected_after"]["mean"] >= 0.85 for n in names)),
        C3=dict(values={c: cells[f"baby/{c}"] for c in sealed},
                passed=bool(sealed) and all(cells[f"baby/{c}"]["mean"] >= 0.85
                                            and cells[f"baby/{c}"]["low"] >= 0.80
                                            for c in sealed)),
        C4=dict(values={n: cells[f"baby/{n}/switch_within_3"] for n in names},
                conflicts=sum(len(r["conflicts"]) for r in rows),
                conflicts_in_probes=sum(len(p["conflicts"]) for v in baby for p in v["probes"]),
                passed=all(cells[f"baby/{n}/switch_within_3"] >= 0.90 for n in names)),
        C5=dict(harm_without_memory=harm, memory_use=use, C5a=c5a, C5b=c5b, C5c=c5c,
                passed=bool(c5a and c5b and c5c)),
        C6=dict(invalid=invalid, passed=not invalid),
        C7_partial=dict(false_rules=false_rules, probes_novel=novel, peak_bytes=peak,
                        passed=bool(false_rules == 0 and novel and peak < 16_000_000)),
    )
    return dict(cells=cells, gates=gates, belief_finding=belief, cpu_s=sum(v["cpu_s"] for v in results.values()),
                slowest_decision_s=max(r["slowest_decision_s"] for r in rows),
                stats={k: sum(v["stats"][k] for v in baby) for k in baby[0]["stats"]})


def run(names, lifetimes, pool):
    return dict(pool.map(run_lifetime, list(product(names, CONDITIONS, lifetimes, ARMS)),
                         chunksize=2))


def show(summary, names):
    for key, v in summary["cells"].items():
        if key.split("/")[0] in ("baby", "ablated", "conventional") or "compose" in key:
            print(f"{key:38}", f"{v['mean']:.3f} [{v['low']:.3f}]" if isinstance(v, dict)
                  else f"{v:.3f}")
    for name, gate in summary["gates"].items():
        print(name, "pass" if gate["passed"] else "FAIL",
              {k: v for k, v in gate.items() if k not in ("passed", "values")})
    print("belief finding", summary["belief_finding"])
    print("stats", summary["stats"])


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
    names = ("alpha", "beta", "sealed")
    started = time.time()
    results = run(names, FINAL, pool)
    (out / "checkpoints").mkdir()
    for (name, condition, seed, arm), data in results.items():
        stem = f"{name}-{condition}-{seed}-{arm}"
        if data["checkpoint"] is not None:
            (out / "checkpoints" / (stem + ".pkl")).write_bytes(data["checkpoint"])
        with gzip.open(out / (stem + ".json.gz"), "xt") as handle:
            json.dump({k: v for k, v in data.items() if k != "checkpoint"}, handle)
    summary = summarize(results, names, FINAL)
    summary.update(commit=head, seconds=time.time() - started)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    show(summary, names)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    with ProcessPoolExecutor(max_workers=WORKERS) as executor:
        if mode == "final":
            final(executor)
        elif mode == "development":
            seeds = tuple(int(s) for s in sys.argv[2:])
            if not seeds or not set(seeds) <= set(DEVELOPMENT):
                raise SystemExit("Give development lifetimes 30001-30012")
            names = ("alpha", "beta")
            show(summarize(run(names, seeds, executor), names, seeds), names)
        else:
            raise SystemExit("usage: py -3.12 -m stage11.study development SEEDS | final")
