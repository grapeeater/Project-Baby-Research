"""Stage XVII: rerun lifetimes on audit physics. Compares every test outcome with the saved rows,
validates every built task against the protocol with the audit's own search, checks stored
knowledge after every training episode, and checks that frozen testing changes nothing learned.

py -3.12 stage17/audit/a17_rerun.py [world ...]      writes out_a17_rerun_<tag>.json
"""
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import copy, deepcopy
from pathlib import Path
from random import Random

import audit_common as A
from audit_common import ROOT, TOP, closure, dead_end_reachable, drive, feasible, lk, shortest

HERE = Path(__file__).resolve().parent
KINDS = ("short", "long", "setback", "order_trap", "route_length", "route_trap", "look",
         "free_long", "free_setback")


class NoLocks:
    def __init__(self, r):
        self.right, self.requires = r.right, r.requires


def state_hash(lr):
    rel = [lr.relations] + ([lr.locking] if hasattr(lr, "locking") else [])
    blob = [(sorted(r.yes), sorted(r.no), sorted(map(sorted, r.some))) for r in rel]
    blob.append([sorted((k, v) for k, v in m.own.items()) for m in lr.contexts])
    blob.append(lr.current)
    blob.append(sorted((k, v) for k, v in lr.record.items()) if hasattr(lr, "record") else None)
    return hashlib.sha256(repr(blob).encode()).hexdigest()


def validate(rules, kind, made, seen):
    """Protocol property of a task, by the audit's own search. Returns a list of problems."""
    bad = []
    scene = made[0] if isinstance(made, tuple) else made
    T, G = scene.targets, scene.goals
    if len(set(T)) != len(T):
        bad.append("duplicate targets")
    if not [g for g in G if feasible(rules, T, g)]:
        bad.append("cannot be finished")
    sizes = {g: len(closure(rules, T, g)) for g in G}
    key = frozenset(T[i] for i in closure(rules, T, G[0]))
    if kind == "short":
        if not 3 <= sizes[G[0]] <= 5:
            bad.append("size")
        if key in seen:
            bad.append("seen in training")
    if kind == "long" and not 8 <= sizes[G[0]] <= 10:
        bad.append("size")
    if kind == "setback" and not 5 <= sizes[G[0]] <= 7:
        bad.append("size")
    if kind == "order_trap":
        if not 4 <= sizes[G[0]] <= 6:
            bad.append("size")
        if not dead_end_reachable(rules, T, G[0]):
            bad.append("no order loses the goal")
        if key in seen:
            bad.append("seen in training")
    if kind in ("route_length", "route_trap"):
        if len(G) != 2:
            bad.append("goals")
        else:
            a, b = sorted(G, key=sizes.get)
            if sizes[b] - sizes[a] < 2:
                bad.append("lengths")
            fa, fb = feasible(rules, T, a), feasible(rules, T, b)
            if kind == "route_length" and not (fa and fb):
                bad.append("a route is impossible")
            if kind == "route_trap" and (fa or not fb):
                bad.append("trap wrong")
            if made[1] != (a if kind == "route_length" else b):
                bad.append("right goal label")
    return bad


def common_plan(rules, scene, h, k):
    """Look tasks: does one optimal plan work for every value the hidden attribute could have?"""
    T, goal = scene.targets, scene.goals[0]
    others = T[:h] + T[h + 1:]
    views = []
    for v in range(4):
        attrs = tuple(v if i == k else x for i, x in enumerate(T[h]))
        if attrs in others:
            continue
        V = T[:h] + (attrs,) + T[h + 1:]
        need = closure(rules, V, goal)
        ch = tuple(rules.right(False, s, attrs) for s in (0, 1)) if h in need else None
        before = {a: {b for b in need if b != a and (rules.requires(V[a], V[b])
                                                     or lk(rules, V[a], V[b]))} for a in need}
        views.append((frozenset(need), ch, before))
    if len({(n, c) for n, c, _ in views}) > 1:
        return False
    need = views[0][0]
    left = {a: set().union(*(b[a] for _, _, b in views)) for a in need}
    while left:
        free = [a for a, bs in left.items() if not bs]
        if not free:
            return False
        for a in free:
            del left[a]
        for bs in left.values():
            bs.difference_update(free)
    return True


def run(task):
    name, seed, arm = task
    import importlib
    from stage11.env import Scene
    from stage13.learner import Tiered
    from stage17 import measure, tasks
    from stage17.learner import Child, Planning, Previous
    rules = importlib.import_module("stage17.sealed." + name).Family(seed)
    learner = dict(child=Child, previous=Previous, new=Planning)[arm]("baby")
    out = dict(task=task, false_ever=0, false_rules=0, problems=[], mutated=0,
               look_common=[0, 0, 0, 0], train_fail=0, train_unsolved=0)
    seen, early = set(), {}
    for index in range(150):
        if arm == "new" and index in (5, 20, 50):
            early[index] = deepcopy(learner)
        scene = tasks.training(rules, Random(f"xvii-train/{name}/{seed}/{index}"))
        if not feasible(rules, scene.targets, scene.goals[0]):
            out["problems"].append(("training", index, "cannot be finished"))
        level = learner.level(scene) if arm != "child" else None
        row = drive(learner, rules, scene, False, 80)
        if arm != "child":
            learner.finish(level, row["solved"], len(scene.targets))
        seen.add(frozenset(scene.targets[i] for i in closure(rules, scene.targets, scene.goals[0])))
        out["false_rules"] += row["false_rules"]
        out["train_fail"] += sum(1 - x[2] for x in row["log"])
        out["train_unsolved"] += not row["solved"]
        out["false_ever"] += (A.bad_relation(rules.requires, learner.relations)
                              + A.bad_choices(rules, learner, (False,)))
        if arm == "new":
            out["false_ever"] += A.bad_relation(lambda a, b: lk(rules, a, b), learner.locking)
    learner.relations.tier()
    arms, curve = [(arm, learner)], {}

    def frozen(lr):
        c = copy(lr)
        c.frozen = True
        return c

    def test(tested, kinds, label):
        res = {k: [] for k in KINDS}
        for kind in kinds:
            if kind == "look" and not hasattr(tested, "worth_looking"):
                continue
            world = NoLocks(rules) if kind.startswith("free_") else rules
            base = kind.removeprefix("free_")
            for index in range(20):
                made = measure.build(world, name, seed, base, index, seen)
                if label == arm and base != "look":
                    for p in validate(world, base, made, seen):
                        out["problems"].append((kind, index, p))
                if base in ("short", "long", "order_trap"):
                    r = drive(frozen(tested), world, made, False, 0)
                    res[kind].append(dict(success=r["success"], solved=r["solved"],
                                          used=r["used"], shortest=r["shortest"]))
                elif base == "setback":
                    rng = Random(f"xvii-reset/{name}/{seed}/{index}")
                    need = closure(world, made.targets, made.goals[0])
                    trigger, st = rng.randrange(1, len(need)), dict(hit=False)

                    def hook(w, need=need, trigger=trigger, st=st, rng=rng, made=made):
                        if any(w.d[g] == TOP for g in made.goals):
                            return
                        done = sorted(i for i in need if w.d[i] == TOP)
                        if not st["hit"] and len(done) >= trigger:
                            w.d[rng.choice(done)] = 0
                            st["hit"] = True
                    r = drive(frozen(tested), world, made, False,
                              shortest(world, made.targets, made.goals) + 2 + TOP, hook=hook)
                    res[kind].append(dict(success=r["solved"], hit=st["hit"]))
                elif base == "look":
                    scene, h, k = made
                    depends = index % 2 == 0
                    if label == arm:
                        same = common_plan(world, scene, h, k)
                        out["look_common"][0 if depends else 2] += 1
                        out["look_common"][1 if depends else 3] += same
                        if not feasible(world, scene.targets, scene.goals[0]):
                            out["problems"].append((kind, index, "cannot be finished"))
                    mine = frozen(tested)
                    hidden = tuple(None if i == k else v for i, v in enumerate(scene.targets[h]))
                    shown = Scene(scene.targets[:h] + (hidden,) + scene.targets[h + 1:], scene.goals)
                    looked, assumed = mine.worth_looking(shown, h, k)
                    r = drive(mine, world, scene, False, 0, view=scene if looked else assumed)
                    res[kind].append(dict(depends=depends, looked=bool(looked), success=r["success"]))
                else:
                    scene, right = made
                    r = drive(frozen(tested), world, scene, False, 40)
                    fin = next((g for g in scene.goals if r["dials"][g] == TOP), None)
                    best = TOP * len(closure(world, scene.targets, right))
                    res[kind].append(dict(chosen=fin == right,
                                          success=fin is not None and r["used"] <= best + 2,
                                          used=r["used"], shortest=best))
        return res

    if arm == "new":
        learner.locking.tier()
        wiped = frozen(learner)
        wiped.locking = Tiered()
        arms += [("unlearned", wiped), ("untrained", Planning("baby"))]
        for ep, snap in early.items():
            r = test(snap, ("order_trap", "route_trap"), "curve")
            curve[ep] = {k: sum(t["success"] for t in r[k]) / len(r[k])
                         for k in ("order_trap", "route_trap")}
    before = state_hash(learner)
    out["results"] = {label: test(tested, KINDS, label) for label, tested in arms}
    out["mutated"] = int(state_hash(learner) != before)
    out["curve"] = curve
    out["wrong_prereq"] = A.wrong_beliefs(rules.requires, learner.relations)
    if arm == "new":
        out["wrong_lock"] = A.wrong_beliefs(lambda a, b: lk(rules, a, b), learner.locking)
        out["locks_known"] = len(learner.locking.yes)
        out["lock_tier"] = learner.locking.tier()
    out["proven"] = len(learner.relations.yes)
    out["tier"] = learner.relations.tier()
    return out


def compare(o, rows):
    """Differences between an audit rerun and the saved rows."""
    name, seed, arm = o["task"]
    diff = 0
    for label, res in o["results"].items():
        row = rows[name, seed, label]
        for kind in KINDS:
            saved = [{k: v for k, v in t.items() if k != "slowest_s"} for t in row["tests"][kind]]
            diff += saved != res[kind]
        if label == "new":
            diff += {int(k): v for k, v in row["curve"].items()} != o["curve"]
            diff += row["locks_known"] != o["locks_known"]
    return diff


if __name__ == "__main__":
    d = json.load(open(ROOT / "stage17" / "results" / "final-1.json"))
    rows = {(r["family"], r["seed"], r["arm"]): r for r in d["rows"]}
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    worlds = args or d["summary"]["judged"]
    # every `new` lifetime, and the two older learners on the first four seeds of each world
    work = [(n, s, "new") for n in worlds for s in range(97001, 97025)]
    work += [(n, s, a) for n in worlds for s in range(97001, 97005) for a in ("child", "previous")]
    if "--one" in sys.argv:
        work = [("m2", 97023, "new")]
    outs, tot = [], dict(n=0, diff=0, false_ever=0, false_rules=0, problems=0, mutated=0)
    with ProcessPoolExecutor(max_workers=8) as pool:
        for o in pool.map(run, work, chunksize=1):
            o["diff"] = compare(o, rows) if o["task"][0] in d["summary"]["judged"] else None
            outs.append(o)
            tot["n"] += 1
            tot["diff"] += o["diff"] or 0
            for k in ("false_ever", "false_rules", "mutated"):
                tot[k] += o[k]
            tot["problems"] += len(o["problems"])
            if tot["n"] % 24 == 0 or "--one" in sys.argv:
                print(tot, flush=True)
    print("TOTAL", tot)
    tag = "one" if "--one" in sys.argv else "_".join(args) if args else "all"
    json.dump(outs, open(HERE / f"out_a17_rerun_{tag}.json", "w"), default=list)
