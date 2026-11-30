"""Were earlier abilities kept by the Stage XVIII learner (Persisting)?

xvi     the Stage XVIb lifetimes (a changed law, and a law that alternates) on the registered worlds
        and seeds, every n-th saved lifetime: Persisting beside the saved Stage XVI learner rows.
single  inside one Stage XVII world with locks, new seeds: every learning action, stored fact and
        frozen test answer of Persisting against Planning.

py -3.12 stage18/audit/a18_kept.py xvi <stride> <workers>
py -3.12 stage18/audit/a18_kept.py single <n_seeds> <workers>
"""
import importlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import copy, deepcopy
from random import Random

from a18_common import HERE, ROOT, TOP, closure, drive
import audit_common as A  # noqa: E402


def changed_at(condition, i):
    if condition == "change":
        return i >= 90
    return i >= 60 and (i < 120 or (i - 120) // 10 % 2 == 1)


def episode(lr, rules, scene, changed, limit):
    """Stage XI style task (no locks; every goal required), for a learner with the lock interface."""
    need = set()
    for g in scene.goals:
        need |= closure(rules, scene.targets, g)
    T = scene.targets
    lr.start(scene)
    w = A.World(rules, T, changed)
    log, bad = [], 0
    for _ in range(limit or 2 * len(need) + 2):
        before = tuple(w.d)
        act = lr.choose(before, frozenset())
        if act is None:
            break
        ok, newly, spared = w.step(*act)
        lr.observe(before, act, ok)
        if newly or spared:
            lr.see_locks(act[0], newly, spared)
        log.append((act[0], act[1], int(ok)))
        if not lr.frozen:
            bad += sum(not mask >> rules.right(changed, s, a) & 1 for s, a, mask in lr.written)
        if all(w.d[g] == TOP for g in scene.goals):
            break
    solved = all(w.d[g] == TOP for g in scene.goals)
    affected = any(rules.right(False, s, T[i]) != rules.right(True, s, T[i]) for i in need for s in (0, 1))
    return dict(solved=solved, success=solved and len(log) <= 2 * len(need) + 2, log=log, false_rules=bad, affected=affected)


def run_xvi(task):
    name, condition, seed = task
    from stage12 import study as xii
    from stage18.learner import Persisting
    rules = importlib.import_module("stage16b.sealed." + name).Family(seed)
    lr = Persisting("baby")
    eps, seen, bad = [], set(), 0
    for i in range(180):
        scene = xii.training_scene(rules, name, seed, i)
        level = lr.level(scene)
        r = episode(lr, rules, scene, changed_at(condition, i), 80)
        lr.finish(level, r["solved"], len(scene.targets))
        seen.add(xii.needed_set(rules, scene))
        bad += r["false_rules"]
        # stored facts in every memory: prerequisites against the world, choices against either law
        for m in lr.worlds:
            bad += A.bad_relation(rules.requires, m["relations"])
            for c in m["contexts"]:
                bad += sum(not any(mask >> rules.right(law, s, a) & 1 for law in (False, True)) for (s, a), mask in c.own.items())
        eps.append([bool(r["affected"]), bool(r["success"]), len(r["log"])])
    probes = []
    if condition == "change":
        for i in range(20):
            c = deepcopy(lr)
            c.frozen = True
            scene = xii.probe_scene(rules, name, seed, "unaffected", i, seen)
            probes.append(bool(episode(c, rules, scene, True, 0)["success"]))
    return dict(key=[name, condition, seed], episodes=eps, probes=probes, false=bad, memories=len(lr.worlds),
                events={e: lr.events.count(e) for e in set(lr.events)})


def reaches(values, target=0.9, window=10):
    for k in range(window, len(values) + 1):
        if sum(values[k - window:k]) / window >= target - 1e-9:
            return k
    return None


def table(rows):
    def mean(v):
        v = list(v)
        return sum(v) / len(v) if v else None
    ch = [r for r in rows if r["key"][1] == "change"]
    al = [r for r in rows if r["key"][1] == "alternate"]
    seqs = [[ok for a, ok, _ in r["episodes"][90:] if a] for r in ch]
    curve = [mean(s[k] for s in seqs if len(s) > k) for k in range(max(map(len, seqs)))]
    ret = []
    for r in al:
        for s0 in (120, 130, 140, 150, 160, 170):
            hit = [ok for a, ok, _ in r["episodes"][s0:s0 + 10] if a]
            if hit:
                ret.append(hit[0])
    return dict(lifetimes=len(rows), A1_first30=round(mean(ok for r in ch for a, ok, _ in r["episodes"][90:120] if a), 4), A2_to_90=reaches(curve),
                A3_late=round(mean(ok for r in ch for a, ok, _ in r["episodes"][150:] if a), 4), A4_return=round(mean(ret), 4),
                A5_unaffected=round(mean(x for r in ch for x in r["probes"]), 4),
                stable_before=round(mean(ok for r in rows for _, ok, _ in r["episodes"][30:60]), 4))


def run_single(task):
    name, seed = task
    from stage17 import measure, tasks
    from stage17.learner import Planning
    from stage18.learner import Persisting
    rules = importlib.import_module("stage17.sealed." + name).Family(seed)
    old, new = Planning("baby"), Persisting("baby")
    first, seen = None, set()
    for i in range(150):
        scene = tasks.training(rules, Random(f"audit18-single/{name}/{seed}/{i}"))
        logs = []
        for lr in (old, new):
            level = lr.level(scene)
            r = drive(lr, rules, scene, False, 80)
            lr.finish(level, r["solved"], len(scene.targets))
            logs.append(r["log"])
        seen.add(frozenset(scene.targets[x] for x in closure(rules, scene.targets, scene.goals[0])))
        if logs[0] != logs[1] and first is None:
            first = i
    facts = all(getattr(old, k).yes == getattr(new, k).yes and getattr(old, k).no == getattr(new, k).no for k in ("relations", "locking"))
    facts = facts and [sorted(c.own.items()) for c in old.contexts] == [sorted(c.own.items()) for c in new.contexts]
    differ = asked = 0
    for kind in ("short", "long", "order_trap"):
        for index in range(20):
            made = measure.build(rules, name, seed, kind, index, seen)
            if made is None:
                continue
            pair = []
            for lr in (old, new):
                c = copy(lr)
                c.frozen = True
                level = c.level(made)
                pair.append((level, round(float(c.stated(level, len(made.targets))), 9), drive(c, rules, made, False, 0)["log"]))
            asked += 1
            differ += pair[0] != pair[1]
    return dict(task=task, first_different_task=first, same_facts=bool(facts), questions=asked, different_questions=differ,
                memories=len(new.worlds), events=list(new.events))


if __name__ == "__main__":
    mode, n, workers = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    if mode == "xvi":
        d = json.load(open(ROOT / "stage16b" / "results" / "final-1.json"))
        judged = d["summary"]["judged"]
        saved = {(r["family"], r["condition"], r["seed"]): r for r in d["rows"] if r["arm"] == "new" and r["family"] in judged}
        work = sorted(saved)[::n]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            outs = list(pool.map(run_xvi, work, chunksize=1))
        json.dump(outs, open(HERE / "out_kept_xvi.json", "w"))
        old = [dict(key=list(k), episodes=saved[k]["episodes"], probes=saved[k]["probes"]) for k in work]
        same = sum([list(e) for e in saved[tuple(o["key"])]["episodes"]] == o["episodes"] for o in outs)
        text = (f"Stage XVIb lifetimes rerun with the Stage XVIII learner: {len(outs)} (every {n}th of {len(saved)})\n"
                f"  Stage XVI learner, saved rows, same lifetimes: {table(old)}\n"
                f"  Stage XVIII learner:                          {table(outs)}\n"
                f"  lifetimes identical episode for episode: {same}; false stored facts: {sum(o['false'] for o in outs)}\n"
                f"  lifetimes ending with more than one memory: {sum(o['memories'] > 1 for o in outs)}"
                f" (change {sum(o['memories'] > 1 for o in outs if o['key'][1] == 'change')}, alternate {sum(o['memories'] > 1 for o in outs if o['key'][1] == 'alternate')});"
                f" searches opened {sum(o['events'].get('search', 0) for o in outs)}, false alarms {sum(o['events'].get('false alarm', 0) for o in outs)}\n")
        for cond in ("change", "alternate"):
            for many in (False, True):
                mine = [o for o in outs if o["key"][1] == cond and (o["memories"] > 1) == many]
                if mine:
                    aff = [ok for o in mine for a, ok, _ in o["episodes"][90:120] if a]
                    late = [ok for o in mine for a, ok, _ in o["episodes"][150:] if a]
                    text += f"  {cond}, {'more than one memory' if many else 'one memory'}: {len(mine)} lifetimes, affected first 30 {sum(aff) / len(aff):.3f}, late {sum(late) / len(late):.3f}\n"
        print(text)
        open(HERE / "out_kept_xvi.txt", "w").write(text)
    else:
        work = [(f"m{i}", s) for i in (1, 2, 3, 4, 5, 7, 8) for s in range(990001, 990001 + n)]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            outs = list(pool.map(run_single, work, chunksize=1))
        json.dump(outs, open(HERE / "out_kept_single.json", "w"))
        text = (f"inside one Stage XVII world, Persisting against Planning: {len(outs)} lifetimes of 150 tasks\n"
                f"  with a different learning action: {sum(o['first_different_task'] is not None for o in outs)}; with different stored facts:"
                f" {sum(not o['same_facts'] for o in outs)}; different frozen answers: {sum(o['different_questions'] for o in outs)} of"
                f" {sum(o['questions'] for o in outs)}; with more than one memory: {sum(o['memories'] > 1 for o in outs)}\n")
        print(text)
        open(HERE / "out_kept_single.txt", "w").write(text)
