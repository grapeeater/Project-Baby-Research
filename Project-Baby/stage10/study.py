"""Stage X runs.

py -3.12 -m stage10.study development 10001 10002 10003
py -3.12 -m stage10.study final            after the code is committed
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

import numpy as np

from accounting import resident_bytes
from stage10.env import CONDITIONS, EPISODES, FAMILIES, MAX_ACTIONS, SLACK, Episode, World
from stage10.learner import ARMS, Learner

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FINAL = tuple(range(20001, 20025))
DEVELOPMENT = tuple(range(10001, 10013))
PROBES = 20
WORKERS = 8
FROZEN_FILES = ("stage10/PROTOCOL.md", "stage10/__init__.py", "stage10/env.py",
                "stage10/learner.py", "stage10/study.py", "stage10/verify.py",
                "stage10/test_stage10.py", "accounting.py")


def run_episode(learner, scene, law, limit):
    learner.start(scene)
    episode = Episode(scene, law)
    shortest = episode.shortest()
    log, solved, slowest = [], False, 0.0
    for _ in range(limit if limit else shortest + SLACK):
        before = time.perf_counter()
        action = learner.choose(tuple(episode.dials), episode.held)
        slowest = max(slowest, time.perf_counter() - before)
        if action is None:
            break
        dials, held = tuple(episode.dials), episode.held
        advanced = episode.step(action)
        learner.observe(dials, held, action, advanced)
        log.append([*action, int(advanced)])
        if episode.solved():
            solved = True
            break
    return dict(success=solved and len(log) <= shortest + SLACK, solved=solved,
                actions=len(log), shortest=shortest, log=log, slowest_decision_s=slowest)


def describe(scene, law):
    return dict(targets=scene.targets, goals=scene.goals, items=scene.items,
                law=dict(axis=law.axis, choice=law.choice, gate_axis=law.gate_axis,
                         gate=law.gate))


def probe(learner, world, kind, law):
    """Frozen evaluation on copies: nothing persists from one probe to the next."""
    rows = []
    for index in range(PROBES):
        copy = deepcopy(learner)
        copy.frozen = True
        copy.stats = dict.fromkeys(copy.stats, 0)
        if copy.arm == "blank":
            copy.contexts, copy.current = [type(copy.know)()], 0
        scene = world.scene(kind, index)
        row = run_episode(copy, scene, law, 0)
        relations = {s[0]: s[1] for s in copy.sources if s is not None}
        row.update(describe(scene, law), kind=kind, index=index, stats=copy.stats,
                   two_sources=len(set(relations.values())) >= 2)
        rows.append(row)
    return rows


def wrong_context_errors(world, scene, law, log):
    """Failed actions that would have been right under the other law."""
    other = world.b if law == world.a else world.a
    episode, count = Episode(scene, law), 0
    for action in log:
        verb = action[0]
        if verb != "take":
            target = action[1]
            choice = action[2] if verb == "press" else episode.held
            step = episode.dials[target]
            if (not action[-1] and step < 2 and not episode.blocked(target)
                    and choice == other.right(step, scene.targets[target])):
                count += 1
        episode.step(action[:-1])
    return count


def run_lifetime(task):
    family, condition, lifetime, arm = task
    started = time.process_time()
    world = World(family, lifetime)
    learner = Learner(arm)
    episodes, probes, peak, violations = [], [], 0, 0
    changed = False
    for index in range(EPISODES):
        law = world.law(condition, index)
        if condition in ("sudden", "gradual") and law == world.b and not changed:
            changed = True
            probes += [dict(r, when="before")
                       for r in probe(learner, world, "unaffected", world.a)]
        scene = world.scene("train", index)
        row = run_episode(learner, scene, law, MAX_ACTIONS)
        row.update(describe(scene, law), index=index, changed=law == world.b,
                   wrong_context=wrong_context_errors(world, scene, law, row["log"]))
        episodes.append(row)
        violations += learner.violations()
        peak = max(peak, resident_bytes(learner))
    if condition == "stable":
        for kind in ("combo", "layout"):
            probes += [dict(r, when="end") for r in probe(learner, world, kind, world.a)]
    if condition in ("sudden", "gradual"):
        probes += [dict(r, when="after") for r in probe(learner, world, "unaffected", world.b)]
    return task, dict(family=family, condition=condition, lifetime=lifetime, arm=arm,
                      episodes=episodes, probes=probes, peak_bytes=peak,
                      violations=violations, stats=learner.stats,
                      contexts=len(learner.contexts),
                      actions=sum(r["actions"] for r in episodes + probes),
                      cpu_s=time.process_time() - started,
                      checkpoint=pickle.dumps(learner) if arm == "baby" else None)


def interval(per_lifetime):
    """Mean success with a bootstrap over lifetimes."""
    values = np.asarray(per_lifetime, dtype=float)
    picks = np.random.default_rng(80_000).integers(0, len(values), (10_000, len(values)))
    low, high = np.percentile(values[picks].mean(1), [2.5, 97.5])
    return dict(mean=float(values.mean()), low=float(low), high=float(high))


def recovery(run, change, end):
    """Behaviour after a change: failures before and after five successes in a row."""
    rows = run["episodes"][change:end]
    wins = [r["success"] for r in rows]
    start = next((i for i in range(len(wins) - 4) if all(wins[i:i + 5])), None)
    first = len(rows) if start is None else start
    return dict(recovered=start is not None,
                early_failures=sum(not w for w in wins[:first]),
                actions_to_recover=sum(r["actions"] for r in rows[:first]),
                later_failures=sum(not w for w in wins[first:]),
                wrong_context=sum(r["wrong_context"] for r in rows))


def changes(results, lifetimes):
    out = {}
    windows = dict(sudden=((30, 60),), gradual=((20, 60),), **{"return": ((20, 40), (40, 60))})
    for arm, family in product(ARMS, FAMILIES):
        for condition, spans in windows.items():
            for lo, hi in spans:
                rows = [recovery(results[family, condition, L, arm], lo, hi) for L in lifetimes]
                out[f"{arm}/{family}/{condition}/{lo}-{hi - 1}"] = dict(
                    recovered=sum(r["recovered"] for r in rows), lifetimes=len(rows),
                    **{k: float(np.mean([r[k] for r in rows])) for k in
                       ("early_failures", "actions_to_recover", "later_failures",
                        "wrong_context")})
    return out


def summarize(results, lifetimes):
    def rate(family, condition, arm, pick):
        return interval([np.mean([r["success"] for r in
                                  pick(results[family, condition, L, arm])])
                         for L in lifetimes])

    def probes(kind, when):
        return lambda run: [r for r in run["probes"] if r["kind"] == kind and r["when"] == when]

    def window(lo, hi):
        return lambda run: run["episodes"][lo:hi]

    categories = {}
    for arm in ARMS:
        for family in FAMILIES:
            for kind in ("combo", "layout"):
                categories[f"{arm}/{family}/{kind}"] = rate(family, "stable", arm,
                                                            probes(kind, "end"))
            for condition in ("sudden", "gradual"):
                categories[f"{arm}/{family}/{condition}/last10"] = rate(family, condition, arm,
                                                                        window(50, 60))
                for when in ("before", "after"):
                    categories[f"{arm}/{family}/{condition}/unaffected_{when}"] = rate(
                        family, condition, arm, probes("unaffected", when))
            categories[f"{arm}/{family}/return/40-59"] = rate(family, "return", arm,
                                                              window(40, 60))
            categories[f"{arm}/{family}/stable/50-59"] = rate(family, "stable", arm,
                                                              window(50, 60))

    def value(key, arm="baby"):
        return categories[f"{arm}/{key}"]

    generalise = [f"{f}/{k}" for f in FAMILIES for k in ("combo", "layout")]
    retention = [f"{f}/{c}" for f in FAMILIES
                 for c in ("sudden/unaffected_after", "gradual/unaffected_after", "return/40-59")]
    pooled = float(np.mean([value(k)["mean"] for k in generalise]))
    combos = [r for f in FAMILIES for L in lifetimes
              for r in results[f, "stable", L, "baby"]["probes"]
              if r["kind"] == "combo" and r["success"]]
    share = sum(r["two_sources"] for r in combos) / len(combos) if combos else 0.0
    invalid = [k for k in generalise + retention if value(k, "blank")["mean"] >= 0.5]
    baby = [results[k] for k in results if k[3] == "baby"]
    violations = sum(r["violations"] for r in baby)
    peak = max(r["peak_bytes"] for r in baby)
    probe_decisions = {k: sum(p["stats"][k] for r in baby for p in r["probes"])
                       for k in ("certain", "uncertain_frozen", "stopped")}
    retained = HERE.parent / "stage9" / "checkpoints" / "shift-9102-replayed.pkl"
    peak += retained.stat().st_size      # the preserved Infant state counts against the ceiling
    gates = dict(
        T1=dict(pooled=pooled, lowest_low=min(value(k)["low"] for k in generalise),
                passed=bool(pooled >= 0.9 and all(value(k)["low"] >= 0.8 for k in generalise))),
        T2=dict(share=share, successful_combos=len(combos), passed=bool(share >= 0.5)),
        T3=dict(values={f"{f}/{c}": value(f"{f}/{c}/last10")["mean"]
                        for f in FAMILIES for c in ("sudden", "gradual")},
                passed=bool(all(value(f"{f}/{c}/last10")["mean"] >= 0.8
                                for f in FAMILIES for c in ("sudden", "gradual")))),
        T4=dict(values={k: value(k)["mean"] for k in retention},
                passed=bool(all(value(k)["mean"] >= 0.85 for k in retention))),
        T5=dict(blank={k: value(k, "blank")["mean"] for k in generalise + retention},
                passed=not invalid, invalid=invalid),
        T6=dict(violations=violations,
                decisions={k: sum(r["stats"][k] for r in baby) for k in baby[0]["stats"]},
                probe_decisions=probe_decisions,
                passed=violations == 0),
        memory=dict(peak_bytes=peak, passed=peak < 16_000_000),
    )
    return dict(categories=categories, gates=gates, changes=changes(results, lifetimes),
                cpu_s=sum(r["cpu_s"] for r in results.values()),
                slowest_decision_s=max(e["slowest_decision_s"] for r in results.values()
                                       for e in r["episodes"] + r["probes"]),
                max_actions_per_lifetime=max(r["actions"] for r in results.values()))


def run(lifetimes, pool):
    tasks = list(product(FAMILIES, CONDITIONS, lifetimes, ARMS))
    return dict(pool.map(run_lifetime, tasks, chunksize=4))


def show(summary):
    for key, v in summary["categories"].items():
        print(f"{key:44} {v['mean']:.3f} [{v['low']:.3f}, {v['high']:.3f}]")
    for name, gate in summary["gates"].items():
        print(name, "pass" if gate["passed"] else "FAIL",
              {k: v for k, v in gate.items() if k not in ("passed", "blank", "values")})


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def final(pool):
    git("ls-files", "--error-unmatch", "--", *FROZEN_FILES)
    dirty = git("status", "--porcelain", "--", *FROZEN_FILES)
    if dirty:
        raise SystemExit("Commit before the final run:\n" + dirty)
    head = git("rev-parse", "HEAD")
    out = HERE / "results"
    out.mkdir(exist_ok=False)
    started = time.time()
    results = run(FINAL, pool)
    (out / "checkpoints").mkdir()
    for (family, condition, lifetime, arm), data in results.items():
        name = f"{family}-{condition}-{lifetime}-{arm}"
        if data["checkpoint"] is not None:
            (out / "checkpoints" / (name + ".pkl")).write_bytes(data["checkpoint"])
        with gzip.open(out / (name + ".json.gz"), "xt") as handle:
            json.dump({k: v for k, v in data.items() if k != "checkpoint"}, handle)
    summary = summarize(results, FINAL)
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
                raise SystemExit("Give development lifetimes 10001-10012")
            show(summarize(run(seeds, executor), seeds))
        else:
            raise SystemExit("usage: py -3.12 -m stage10.study development SEEDS | final")
