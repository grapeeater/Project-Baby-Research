"""Stages XV, XVb, XVI, XVIb: rerun saved lifetimes on audit physics and compare with the raw rows.
Also checks stored prerequisite facts after every episode.

py -3.12 stage17/audit/a15_16_rerun.py xv|xvb|xvi|xvib [arm ...]
"""
import importlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path

import audit_common as A
from audit_common import ROOT, TOP, closure, drive

HERE = Path(__file__).resolve().parent


def changed_at(condition, i):
    if condition == "change":
        return i >= 90
    if condition == "alternate":
        return i >= 60 and (i < 120 or (i - 120) // 10 % 2 == 1)
    return False


def needed_set(rules, scene):
    need = set()
    for g in scene.goals:
        need |= closure(rules, scene.targets, g)
    return need


def episode(learner, rules, scene, changed, limit):
    """One episode in the Stage XI world (no locks, one or more goals all required)."""
    need = needed_set(rules, scene)
    T = scene.targets
    learner.start(scene)
    w = A.World(rules, T, changed)
    log, bad = [], 0
    for _ in range(limit or 2 * len(need) + 2):
        before = tuple(w.d)
        act = learner.choose(before)
        if act is None:
            break
        ok, _, _ = w.step(*act)
        testing = getattr(learner, "challenge", None) is not None
        learner.observe(before, act, ok)
        log.append((act[0], act[1], int(ok), int(testing)))
        if not learner.frozen:
            bad += sum(not mask >> rules.right(changed, s, a) & 1 for s, a, mask in learner.written)
        if all(w.d[g] == TOP for g in scene.goals):
            break
    solved = all(w.d[g] == TOP for g in scene.goals)
    affected = any(rules.right(False, s, T[i]) != rules.right(True, s, T[i])
                   for i in need for s in (0, 1))
    return dict(solved=solved, success=solved and len(log) <= 2 * len(need) + 2, log=log,
                false_rules=bad, affected=affected, need=need)


def family(stage, name, seed):
    if stage == "xvi":
        return importlib.import_module("stage16.sealed." + name).Family(seed)
    if stage == "xvib":
        return importlib.import_module("stage16b.sealed." + name).Family(seed)
    from stage15.measure import family as f
    return f(name, seed)


def run_adapt(task):
    stage, name, condition, seed, arm = task
    from stage12 import study as xii
    from stage14.learner import Testing
    from stage15b.learner import Knowing
    from stage16.learner import Returning
    rules = family(stage, name, seed)
    learner = dict(child=Testing, previous=Knowing, new=Returning)[arm]("baby")
    eps, seen, bad, ever = [], set(), 0, 0
    for i in range(180):
        scene = xii.training_scene(rules, name, seed, i)
        level = learner.level(scene) if arm != "child" else None
        r = episode(learner, rules, scene, changed_at(condition, i), 80)
        if arm != "child":
            learner.finish(level, r["solved"], len(scene.targets))
        seen.add(xii.needed_set(rules, scene))
        bad += r["false_rules"]
        ever += A.bad_relation(rules.requires, learner.relations)
        eps.append([bool(r["affected"]), bool(r["success"]), len(r["log"])])
    probes = []
    if condition == "change":
        learner.relations.tier()
        for i in range(20):
            c = deepcopy(learner)
            c.frozen = True
            scene = xii.probe_scene(rules, name, seed, "unaffected", i, seen)
            r = episode(c, rules, scene, True, 0)
            probes.append(bool(r["success"]))
            if r["affected"]:
                ever += 10 ** 6            # an "unaffected" probe that is affected
    return dict(key=[name, condition, seed, arm], episodes=eps, probes=probes, false_rules=bad,
                false_ever=ever, wrong=A.wrong_beliefs(rules.requires, learner.relations))


def run_belief(task):
    stage, name, seed, arm = task
    from stage12 import study as xii
    from stage12.learner import pair_id
    from stage14.learner import Testing
    from stage15.learner import HIGH, Settling
    from stage15b.learner import Knowing
    rules = family(stage, name, seed)
    cls = dict(child=Testing, previous=Settling, new=Settling if stage == "xv" else Knowing)[arm]
    learner = cls("baby")
    states = arm != "child"
    seen, failed, bad, ever = set(), 0, 0, 0
    chances, tested = {}, {}
    for i in range(150):
        scene = xii.training_scene(rules, name, seed, i)
        learner.start(scene)
        here = {(pair_id(t, u), t, u) for t in scene.targets for u in scene.targets
                if t != u and learner.relations.probability(t, u) > 0.5 and not rules.requires(t, u)}
        level = learner.level(scene) if states else None
        r = episode(learner, rules, scene, False, 80)
        # replay the log to see which (target, open other) pairs were attempted
        d = [0] * len(scene.targets)
        attempted = set()
        for t, _, ok, _ in r["log"]:
            if d[t] == 0:
                attempted |= {(scene.targets[t], scene.targets[j]) for j in range(len(d))
                              if j != t and d[j] < 2}
            d[t] += ok
        clean = all(ok or testing for _, _, ok, testing in r["log"])
        failed += sum(1 - ok for _, _, ok, _ in r["log"])
        bad += r["false_rules"]
        ever += A.bad_relation(rules.requires, learner.relations)
        if isinstance(learner, Knowing):
            learner.finish(level, r["solved"], len(scene.targets))
        elif states:
            learner.learn_calibration(level, r["solved"] and clean, len(scene.targets))
        for pair, t, u in here:
            if pair not in tested:
                chances[pair] = chances.get(pair, 0) + 1
                if (t, u) in attempted:
                    tested[pair] = chances[pair]
        seen.add(xii.needed_set(rules, scene))
    learner.relations.tier()
    probes = []
    for kind in ("compose", "trap"):
        for i in range(20):
            c = deepcopy(learner)
            c.frozen = True
            scene = xii.probe_scene(rules, name, seed, kind, i, seen)
            c.start(scene)
            confident = c.confident(scene)
            level = c.level(scene) if states else (HIGH if confident else 0)
            stated = c.stated(level, len(scene.targets)) if states else None
            need = needed_set(rules, scene)
            links = [pair_id(scene.targets[a], scene.targets[b]) for a in need for b in need
                     if a != b and rules.requires(scene.targets[a], scene.targets[b])]
            r = episode(c, rules, scene, False, 0)
            row = dict(success=bool(r["success"]), level=level, stated=stated,
                       links_proven=all(p in learner.relations.yes for p in links))
            probes.append((row, [[t, ch, ok] for t, ch, ok, _ in r["log"]]))
    return dict(key=[name, seed, arm], wrong=sum(A.wrong_beliefs(rules.requires, learner.relations)),
                failed_per_episode=failed / 150, false_rules=bad, false_ever=ever,
                testable=len(chances), by_third=sum(1 for v in tested.values() if v <= 3),
                open_after_three=sum(1 for p, n in chances.items() if n >= 3 and tested.get(p, 99) > 3),
                probes=probes)


def main():
    import os
    stride = int(os.environ.get("STRIDE", "1"))        # rerun every stride-th saved lifetime
    stage, arms = sys.argv[1], sys.argv[2:] or ["new"]
    folder = dict(xv="stage15", xvb="stage15b", xvi="stage16", xvib="stage16b")[stage]
    d = json.load(open(ROOT / folder / "results" / "final-1.json"))
    tot = dict(n=0, diff=0, false_rules=0, false_ever=0)
    outs = []
    with ProcessPoolExecutor(max_workers=6) as pool:
        if stage in ("xvi", "xvib"):
            rows = {(r["family"], r["condition"], r["seed"], r["arm"]): r for r in d["rows"]}
            work = [(stage, *k) for k in rows if k[3] in arms][::stride]
            for o in pool.map(run_adapt, work, chunksize=1):
                r = rows[tuple(o["key"])]
                o["diff"] = int([list(e) for e in r["episodes"]] != o["episodes"]) + int(r["probes"] != o["probes"]) \
                    + int(r["false_rules"] != o["false_rules"])
                outs.append(o)
                tot["n"] += 1
                for k in ("diff", "false_rules", "false_ever"):
                    tot[k] += o[k]
                if tot["n"] % 48 == 0:
                    print(tot, flush=True)
        else:
            rows = {(r["family"], r["seed"], r["arm"]): r for r in d["rows"]}
            work = [(stage, *k) for k in rows if k[2] in arms][::stride]
            for o in pool.map(run_belief, work, chunksize=1):
                r = rows[tuple(o["key"])]
                diff = sum(r[k] != o[k] for k in ("wrong", "failed_per_episode", "false_rules", "testable",
                                                    "by_third", "open_after_three"))
                for saved, (mine, log) in zip(r["probes"], o["probes"]):
                    diff += any(saved[k] != mine[k] for k in mine)
                    if "actions" in saved:
                        diff += [list(x) for x in saved["actions"]] != log
                o["diff"] = diff
                o["probes"] = [p for p, _ in o["probes"]]
                outs.append(o)
                tot["n"] += 1
                for k in ("diff", "false_rules", "false_ever"):
                    tot[k] += o[k]
                if tot["n"] % 48 == 0:
                    print(tot, flush=True)
    print("TOTAL", stage, arms, tot)
    json.dump(outs, open(HERE / f"out_rerun_{stage}_{'_'.join(arms)}_every{stride}.json", "w"))


if __name__ == "__main__":
    main()
