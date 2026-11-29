"""Audit experiments beyond the registered ones. Audit physics throughout; unregistered seeds.

py -3.12 stage17/audit/a17_extra.py hard        harder and differently shaped planning tasks
py -3.12 stage17/audit/a17_extra.py odd         lock rules outside the shape authors were given
py -3.12 stage17/audit/a17_extra.py change      a law change inside a world with locks
py -3.12 stage17/audit/a17_extra.py calib       stated confidence on worlds it was not tuned on
py -3.12 stage17/audit/a17_extra.py switch      moving between worlds (Stage XVIII claim)
py -3.12 stage17/audit/a17_extra.py same        without locks, does she act as the Stage XVI learner
"""
import importlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import copy, deepcopy
from pathlib import Path
from random import Random

import audit_common as A
from a15_16_rerun import changed_at, episode, needed_set
from audit_common import ROOT, TOP, closure, dead_end_reachable, drive, feasible, lk, shortest

HERE = Path(__file__).resolve().parent
M = ["m1", "m2", "m3", "m4", "m5", "m7", "m8"]
K = ["k1", "k2", "k3", "k4", "k5", "k6", "k8"]
H = [f"h{i}" for i in range(1, 9)]


def fam(name, seed):
    pack = dict(m="stage17.sealed.", k="stage16b.sealed.", h="stage16.sealed.")[name[0]]
    return importlib.import_module(pack + name).Family(seed)


class NoLocks:
    def __init__(self, r):
        self.right, self.requires = r.right, r.requires


def frozen(lr):
    c = copy(lr)
    c.frozen = True
    return c


def train(rules, name, seed, n=150, cls=None, law=lambda i: False):
    from stage17 import tasks
    from stage17.learner import Planning
    lr = (cls or Planning)("baby")
    seen, ever, rows = set(), 0, []
    for i in range(n):
        scene = tasks.training(rules, Random(f"audit-train/{name}/{seed}/{i}"))
        level = lr.level(scene)
        r = drive(lr, rules, scene, law(i), 80)
        lr.finish(level, r["solved"], len(scene.targets))
        seen.add(frozenset(scene.targets[x] for x in closure(rules, scene.targets, scene.goals[0])))
        ever += A.bad_relation(rules.requires, lr.relations) + r["false_rules"]
        if hasattr(lr, "locking"):
            ever += A.bad_relation(lambda a, b: lk(rules, a, b), lr.locking)
        need = closure(rules, scene.targets, scene.goals[0])
        aff = any(rules.right(False, s, scene.targets[x]) != rules.right(True, s, scene.targets[x])
                  for x in need for s in (0, 1))
        rows.append((aff, r["solved"] and r["used"] <= 2 * len(need) + 2, r["solved"]))
    lr.relations.tier()
    if hasattr(lr, "locking"):
        lr.locking.tier()
    return lr, seen, ever, rows


# ---- harder tasks ---------------------------------------------------------------------
def big_trap(rules, rng, size, pairs):
    from stage17.env import long_scene
    for _ in range(4000):
        s = long_scene(rules, rng, size, 2, 3)
        if s is None or not feasible(rules, s.targets, s.goals[0]):
            continue
        need = closure(rules, s.targets, s.goals[0])
        traps = [(a, b) for a in need for b in need if a != b and lk(rules, s.targets[a], s.targets[b])
                 and b not in closure(rules, s.targets, a)]
        if len(traps) >= pairs and dead_end_reachable(rules, s.targets, s.goals[0]):
            return s
    return None


def equal_routes(rules, rng, want):
    """Two separate routes of the same length. want='trap': exactly one can be finished.
    want='careful': the two-shorter route can be finished only in a lock-avoiding order."""
    from stage11.env import Scene, TUPLES
    from stage17.env import long_scene
    for _ in range(6000):
        size = rng.choice((4, 5))
        first = long_scene(rules, rng, size, 0, 2)
        if first is None:
            continue
        apart = [u for u in TUPLES if u not in first.targets
                 and not any(rules.requires(t, u) or rules.requires(u, t) for t in first.targets)]
        second = long_scene(rules, rng, size if want == "trap" else size + 2, 0, 2, apart) if apart else None
        if second is None:
            continue
        T = tuple(first.targets) + tuple(second.targets)
        g = (first.goals[0], len(first.targets) + second.goals[0])
        a, b = closure(rules, T, g[0]), closure(rules, T, g[1])
        if a & b:
            continue
        fa, fb = feasible(rules, T, g[0]), feasible(rules, T, g[1])
        if want == "trap":
            if len(a) != len(b) or fa == fb:
                continue
            right = g[0] if fa else g[1]
        else:
            if len(b) - len(a) < 2 or not fa or not fb or not dead_end_reachable(rules, T, g[0]):
                continue
            right = g[0]
        order = rng.sample(range(len(T)), len(T))
        where = {old: new for new, old in enumerate(order)}
        goals = [where[g[0]], where[g[1]]]
        rng.shuffle(goals)
        return Scene(tuple(T[i] for i in order), tuple(goals)), where[right]
    return None


def lock_only_look(rules, rng):
    """A look task where only a lock order (not the needed set, choices or prerequisites of the
    hidden target) differs between the values the hidden attribute could have, and no single
    order works for all of them."""
    from stage11.env import build_scene
    from a17_rerun import common_plan
    for _ in range(800):
        scene = build_scene(rules, rng, rng.randrange(3, 6))
        if scene is None or not feasible(rules, scene.targets, scene.goals[0]):
            continue
        T, goal = scene.targets, scene.goals[0]
        need = closure(rules, T, goal)
        for h in sorted(need - {goal}):
            k = rng.randrange(3)
            views, ok = set(), True
            for v in range(4):
                attrs = tuple(v if i == k else x for i, x in enumerate(T[h]))
                if attrs in T[:h] + T[h + 1:]:
                    continue
                V = T[:h] + (attrs,) + T[h + 1:]
                if not feasible(rules, V, goal):
                    ok = False
                    break
                n2 = closure(rules, V, goal)
                views.add((frozenset(n2), tuple(rules.right(False, s, attrs) for s in (0, 1)),
                           frozenset((a, b) for a in n2 for b in n2 if a != b and rules.requires(V[a], V[b]))))
            if ok and len(views) == 1 and not common_plan(rules, scene, h, k):
                return scene, h, k
    return None


def run_hard(task):
    from stage11.env import Scene
    from stage13.learner import Tiered
    name, seed = task
    rules = fam(name, seed)
    lr, seen, ever, _ = train(rules, name, seed)
    wiped = frozen(lr)
    wiped.locking = Tiered()
    out = dict(task=task, false_ever=ever)
    for label, who in (("new", lr), ("unlearned", wiped)):
        res = dict(big_trap=[], equal_trap=[], careful=[], lock_look=[], goal_look=[])
        for i in range(12):
            s = big_trap(rules, Random(f"audit-big/{name}/{seed}/{i}"), 8 + i % 3, 2)
            if s is not None:
                res["big_trap"].append(drive(frozen(who), rules, s, False, 0)["success"])
            for kind in ("trap", "careful"):
                made = equal_routes(rules, Random(f"audit-{kind}/{name}/{seed}/{i}"), kind)
                if made is not None:
                    s, right = made
                    r = drive(frozen(who), rules, s, False, 40)
                    best = TOP * len(closure(rules, s.targets, right))
                    res["equal_trap" if kind == "trap" else "careful"].append(
                        r["dials"][right] == TOP and r["used"] <= best + 2)
            for kind in ("lock_look", "goal_look"):
                if kind == "lock_look":
                    made = lock_only_look(rules, Random(f"audit-look/{name}/{seed}/{i}"))
                else:                     # the goal itself has the hidden value: choices differ
                    from stage11.env import build_scene
                    rng = Random(f"audit-goal/{name}/{seed}/{i}")
                    made = None
                    for _ in range(300):
                        s = build_scene(rules, rng, rng.randrange(3, 6))
                        if s is not None and feasible(rules, s.targets, s.goals[0]):
                            g, k = s.goals[0], rng.randrange(3)
                            vals = [tuple(v if x == k else y for x, y in enumerate(s.targets[g])) for v in range(4)]
                            vals = [a for a in vals if a not in s.targets[:g] + s.targets[g + 1:]]
                            if len({tuple(rules.right(False, st, a) for st in (0, 1)) for a in vals}) > 1 \
                                    and all(feasible(rules, s.targets[:g] + (a,) + s.targets[g + 1:], g) for a in vals):
                                made = (s, g, k)
                                break
                if made is None:
                    continue
                s, h, k = made
                mine = frozen(who)
                hidden = tuple(None if x == k else v for x, v in enumerate(s.targets[h]))
                shown = Scene(s.targets[:h] + (hidden,) + s.targets[h + 1:], s.goals)
                looked, assumed = mine.worth_looking(shown, h, k)
                r = drive(mine, rules, s, False, 0, view=s if looked else assumed)
                res[kind].append((bool(looked), r["success"]))
        out[label] = res
    return out


# ---- longer chains than the stage tested ------------------------------------------------
def run_longer(task):
    from stage17 import tasks
    from stage13.learner import Tiered
    name, seed = task
    rules = fam(name, seed)
    lr, seen, ever, _ = train(rules, name, seed)
    wiped = frozen(lr)
    wiped.locking = Tiered()
    out = dict(task=task, false_ever=ever, new={}, unlearned={}, slowest=0.0)
    import time
    for size in (11, 12, 13, 14, 15):
        for label, who in (("new", lr), ("unlearned", wiped)):
            res = []
            for i in range(8):
                s = tasks.long(rules, Random(f"audit-longer/{name}/{seed}/{size}/{i}"), size)
                if s is None:
                    continue
                t0 = time.perf_counter()
                r = drive(frozen(who), rules, s, False, 0)
                if label == "new":
                    out["slowest"] = max(out["slowest"], (time.perf_counter() - t0) / max(1, r["used"]))
                res.append(bool(r["success"]))
            out[label][size] = res
    return out


# ---- lock rules outside the shape -------------------------------------------------------
class Odd:
    """An eligible world's prerequisites and choices with a lock rule the authors' shape excludes."""
    def __init__(self, base, which):
        self.right, self.requires, self.which = base.right, base.requires, which

    def locks(self, f, o):
        if self.which == "either":           # either of two unrelated conditions
            return (f[0] == o[1] and f[2] > o[2]) or (sum(f) - sum(o) == 3)
        if self.which == "product":          # a product, not a sum
            return (f[0] * o[0]) % 4 == 2 and f[1] != o[1]
        if self.which == "maxmin":           # largest of one equals smallest of the other
            return max(f) == min(o) and f != o and sum(f) > sum(o)
        if self.which == "three":            # the authors' template plus a third condition
            return sum(f) - sum(o) in (1, 2) and f[0] != o[0] and f[1] >= o[1]
        if self.which == "either2":          # the template, or a second unrelated rule
            return (sum(f) - sum(o) in (1, 2) and f[0] != o[0]) or (f[1] == o[2] and f[2] < o[2])
        return sorted(f) == sorted(o)        # "perm": same values in another order


def run_odd(task):
    from stage17 import tasks
    from stage13.learner import Tiered
    name, seed, which = task
    rules = Odd(fam(name, seed), which)
    supported = bool(tasks.supports(rules, Random(f"audit-support/{name}/{seed}/{which}")))
    lr, seen, ever, rows = train(rules, name, seed)
    wiped = frozen(lr)
    wiped.locking = Tiered()
    import numpy as np
    from a_novelty import table, two_value_sets
    truth = np.array(table(rules.locks))
    out = dict(task=task, supported=supported, false_ever=ever, lock_tier=lr.locking.tier(),
               pairs=int(truth.sum()), in_her_form=two_value_sets(truth), locks_known=len(lr.locking.yes),
               train_unsolved_late=sum(not r[2] for r in rows[100:]),
               wrong_lock=A.wrong_beliefs(lambda a, b: lk(rules, a, b), lr.locking),
               train_solved=sum(r[2] for r in rows[100:]) / 50)
    for label, who in (("new", lr), ("unlearned", wiped)):
        res = dict(order_trap=[], route_trap=[], long=[])
        for i in range(20):
            s = tasks.order_trap(rules, Random(f"audit-odd-o/{name}/{seed}/{i}"), seen)
            if s is not None:
                res["order_trap"].append(drive(frozen(who), rules, s, False, 0)["success"])
            made = tasks.route_trap(rules, Random(f"audit-odd-r/{name}/{seed}/{i}"))
            if made is not None:
                s, right = made
                r = drive(frozen(who), rules, s, False, 40)
                res["route_trap"].append(r["dials"][right] == TOP
                                         and r["used"] <= TOP * len(closure(rules, s.targets, right)) + 2)
            s = tasks.long(rules, Random(f"audit-odd-l/{name}/{seed}/{i}"), 8 + i % 3)
            if s is not None:
                res["long"].append(drive(frozen(who), rules, s, False, 0)["success"])
        out[label] = res
    return out


# ---- a law change in a world with locks -------------------------------------------------
def run_change(task):
    from stage17 import tasks
    name, seed = task
    rules = fam(name, seed)
    lr, seen, ever, rows = train(rules, name, seed, 180, law=lambda i: i >= 90)
    after = dict(order_trap=[], route_trap=[])
    for i in range(20):
        s = tasks.order_trap(rules, Random(f"audit-ch-o/{name}/{seed}/{i}"), seen)
        if s is not None:
            after["order_trap"].append(drive(frozen(lr), rules, s, True, 0)["success"])
        made = tasks.route_trap(rules, Random(f"audit-ch-r/{name}/{seed}/{i}"))
        if made is not None:
            s, right = made
            r = drive(frozen(lr), rules, s, True, 40)
            after["route_trap"].append(r["dials"][right] == TOP
                                       and r["used"] <= TOP * len(closure(rules, s.targets, right)) + 2)
    return dict(task=task, false_ever=ever, first30=[ok for a, ok, _ in rows[90:120] if a],
                late=[ok for a, ok, _ in rows[150:] if a], unsolved_after=sum(not s for _, _, s in rows[90:]),
                unsolved_before=sum(not s for _, _, s in rows[:90]), after=after)


# ---- stated confidence on worlds it was not tuned on ---------------------------------------
def run_calib(task):
    from stage12 import study as xii
    from stage12.learner import pair_id
    from stage16.learner import Returning
    name, seed = task
    rules = fam(name, seed)
    if name[0] == "m":
        rules = NoLocks(rules)
    lr = Returning("baby")
    seen, failed, ever = set(), 0, 0
    for i in range(150):
        scene = xii.training_scene(rules, name, seed, i)
        lr.start(scene)
        level = lr.level(scene)
        r = episode(lr, rules, scene, False, 80)
        lr.finish(level, r["solved"], len(scene.targets))
        failed += sum(1 - ok for _, _, ok, _ in r["log"])
        ever += A.bad_relation(rules.requires, lr.relations) + r["false_rules"]
        seen.add(xii.needed_set(rules, scene))
    tier = lr.relations.tier()
    probes = []
    for kind in ("compose", "trap"):
        for i in range(20):
            c = deepcopy(lr)
            c.frozen = True
            scene = xii.probe_scene(rules, name, seed, kind, i, seen)
            c.start(scene)
            level = c.level(scene)
            stated = c.stated(level, len(scene.targets))
            need = needed_set(rules, scene)
            links = [pair_id(scene.targets[a], scene.targets[b]) for a in need for b in need
                     if a != b and rules.requires(scene.targets[a], scene.targets[b])]
            r = episode(c, rules, scene, False, 0)
            probes.append(dict(success=bool(r["success"]), level=level, stated=stated,
                               links_proven=all(p in lr.relations.yes for p in links)))
    return dict(task=task, tier=tier, wrong=A.wrong_beliefs(rules.requires, lr.relations),
                failed_per_episode=failed / 150, false_ever=ever, probes=probes)


# ---- moving between worlds ----------------------------------------------------------------
def run_switch(task):
    from stage12 import study as xii
    from stage16.learner import Returning
    a, b, seed = task
    lr = Returning("baby")
    out = dict(task=task)
    for part, name in (("A", a), ("B", b), ("A2", a)):
        rules = fam(name, seed)
        if name[0] == "m":
            rules = NoLocks(rules)
        ok = []
        for i in range(120):
            scene = xii.training_scene(rules, name + part, seed, i)
            level = lr.level(scene)
            r = episode(lr, rules, scene, False, 80)
            lr.finish(level, r["solved"], len(scene.targets))
            ok.append(bool(r["success"]))
        out[part] = dict(first10=sum(ok[:10]) / 10, last30=sum(ok[-30:]) / 30,
                         false_facts=A.bad_relation(rules.requires, lr.relations),
                         proven=len(lr.relations.yes), memories=len(lr.contexts))
    return out


# ---- without locks, the same behaviour? -----------------------------------------------------
def run_same(task):
    from stage12 import study as xii
    from stage16.learner import Returning
    from stage17.learner import Planning
    name, condition, seed = task
    rules = fam(name, seed)
    if name[0] == "m":
        rules = NoLocks(rules)
    old, new = Returning("baby"), Planning("baby")
    diff = 0
    for i in range(180):
        scene = xii.training_scene(rules, name, seed, i)
        ch = changed_at(condition, i)
        l1 = old.level(scene)
        r1 = episode(old, rules, scene, ch, 80)
        old.finish(l1, r1["solved"], len(scene.targets))
        l2 = new.level(scene)
        new.start(scene)
        w = A.World(rules, scene.targets, ch)
        log = []
        for _ in range(80):
            before = tuple(w.d)
            act = new.choose(before, frozenset())
            if act is None:
                break
            ok, newly, spared = w.step(*act)
            new.observe(before, act, ok)
            if newly or spared:
                new.see_locks(act[0], newly, spared)
            log.append((act[0], act[1], int(ok)))
            if all(w.d[g] == TOP for g in scene.goals):
                break
        new.finish(l2, all(w.d[g] == TOP for g in scene.goals), len(scene.targets))
        diff += [x[:3] for x in r1["log"]] != log or l1 != l2
    return dict(task=task, episodes_different=diff)


def main():
    mode = sys.argv[1]
    seeds = range(990001, 990001 + int(sys.argv[2]) if len(sys.argv) > 2 else 990007)
    work, fn = dict(
        hard=([(n, s) for n in M for s in seeds], run_hard),
        odd=([(n, s, w) for n in ("m2", "m4", "m7") for s in seeds for w in ("either", "product", "maxmin", "perm", "three", "either2")], run_odd),
        longer=([(n, s) for n in M for s in seeds], run_longer),
        change=([(n, s) for n in M for s in seeds], run_change),
        calib=([(n, s) for n in K + H + M for s in seeds], run_calib),
        switch=([(a, b, s) for a, b in (("k1", "k2"), ("k3", "k6"), ("k4", "k8"), ("m1", "k5"), ("k2", "m7"), ("m3", "m5"))
                 for s in seeds], run_switch),
        same=([(n, c, s) for n in K + M for c in ("change", "alternate") for s in seeds], run_same))[mode]
    outs = []
    with ProcessPoolExecutor(max_workers=int(sys.argv[3]) if len(sys.argv) > 3 else 6) as pool:
        for o in pool.map(fn, work, chunksize=1):
            outs.append(o)
            if len(outs) % 10 == 0:
                print(len(outs), "of", len(work), flush=True)
    json.dump(outs, open(HERE / f"out_extra_{mode}.json", "w"), default=list)
    print("done", mode, len(outs))


if __name__ == "__main__":
    main()
