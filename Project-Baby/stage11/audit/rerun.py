"""Rerun registered lifetimes with a chosen learner on the auditor's physics.

py -3.12 stage11/audit/rerun.py frozen            all 864 final lifetimes, frozen learner
py -3.12 stage11/audit/rerun.py prefix            alternate baby lifetimes with the f507971 learner
                                                  (final 40001-40024 x3 families, dev 30001-30012 x2)
py -3.12 stage11/audit/rerun.py devfrozen         development lifetimes, frozen learner (alpha, beta)

Tasks are taken from the saved records (final) or regenerated with study.training_scene (dev,
where nothing was saved). After every action all stored choice rules are compared with a snapshot
and every changed or new entry is checked against the law in force.
"""
import importlib.util
import json
import pickle
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from types import SimpleNamespace

from audit_common import (ARMS, AUDIT, CONDITIONS, FAMILIES, RESULTS, SEEDS, ALL, World, law_b, load,
                    make_family, needed_indices)

MODE = sys.argv[1] if len(sys.argv) > 1 else "frozen"


def learner_module():
    if MODE == "prefix":
        spec = importlib.util.spec_from_file_location("learner_f507971",
                                                      AUDIT / "learner_f507971.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules["learner_f507971"] = module
        spec.loader.exec_module(module)
        return module
    import stage11.learner as module
    return module


def alive_count(module, no, yes):
    return sum(1 for m, _ in module.space() if not m & no and yes & m == yes)


def drive(module, learner, family, targets, goals, changed, limit, info):
    scene = SimpleNamespace(targets=tuple(targets), goals=tuple(goals))   # no family inside
    learner.start(scene)
    world = World(family, targets, goals, changed)
    log = []
    budget = limit or world.minimum() + 2
    for _ in range(budget):
        before = tuple(world.dials)
        action = learner.choose(before)
        if action is None:
            break
        i, choice = action
        frozen = learner.frozen
        if not frozen:
            snap = [(id(c), dict(c.own)) for c in learner.contexts]
            old = {(k, v) for _, own in snap for k, v in own.items()}
            no, yes = learner.relations.no, learner.relations.yes
        blocked = world.is_blocked(i)
        ok = world.act(i, choice)
        learner.observe(before, action, ok)
        log.append([i, choice, int(ok)])
        if not frozen:
            for context in learner.contexts:
                for (step, attrs), mask in context.own.items():
                    if ((step, attrs), mask) not in old:
                        info["written"] += 1
                        if not mask >> family.right(changed, step, attrs) & 1:
                            info["false"] += 1
                            info["false_when_blocked"] += blocked
                            info["false_on_failed_action"] += not ok
                            n = alive_count(module, no, yes)
                            info["false_with_hypotheses_alive"] += n > 0
                            info["false_alive_counts"].append(n)
                            info["false_episodes"].append(info["episode"])
        if world.done():
            break
    return log


def final_state(module, learner, family, law_now):
    """Auditor's description of what the learner holds at the end."""
    rel = learner.relations
    true_pairs = [(t, u) for t in ALL for u in ALL if t != u and family.requires(t, u)]
    yes_true = sum(bool(rel.yes & module.pair_bit(t, u)) for t, u in true_pairs)
    false_yes = false_no = 0
    for t in ALL:
        for u in ALL:
            if t != u:
                bit = module.pair_bit(t, u)
                req = family.requires(t, u)
                false_yes += bool(rel.yes & bit) and not req
                false_no += bool(rel.no & bit) and req
    alive = alive_count(module, rel.no, rel.yes)
    believed = sum(rel.probability(t, u) > 0.5 for t, u in true_pairs)
    truth = 0
    for t, u in true_pairs:
        truth |= module.pair_bit(t, u)
    expressible = any(m == truth for m, _ in module.space())
    # choice knowledge of the context in use, against the law in force at the end
    ctx = learner.contexts[learner.current]
    right_top = n = definite_wrong = 0
    for step in (0, 1):
        for attrs in ALL:
            s = ctx.scores(step, attrs)
            n += 1
            right_top += max(range(4), key=s.__getitem__) == family.right(law_now, step, attrs)
    # entries false under BOTH laws in any context (false whatever world the context stands for)
    both = entries = 0
    worst = []
    for c in learner.contexts:
        wrong_a = sum(not m >> family.right(False, s, a) & 1 for (s, a), m in c.own.items())
        wrong_b = sum(not m >> family.right(True, s, a) & 1 for (s, a), m in c.own.items())
        both += sum(not m >> family.right(False, s, a) & 1 and not m >> family.right(True, s, a) & 1
                    for (s, a), m in c.own.items())
        entries += len(c.own)
        worst.append(min(wrong_a, wrong_b))
    return dict(true_pairs=len(true_pairs), yes_true=yes_true, believed_true=believed,
                false_yes=false_yes, false_no=false_no, alive=alive, expressible=expressible,
                choice_top_right=right_top / n, entries=entries, false_under_both_laws=both,
                wrong_under_best_matching_law=sum(worst), contexts=len(learner.contexts),
                pickle_bytes=len(pickle.dumps(learner)))


def one(task):
    name, condition, seed, arm, source = task
    module = learner_module()
    family = make_family(name, seed)
    learner = module.Learner(arm)
    info = Counter()
    info = dict(written=0, false=0, false_when_blocked=0, false_on_failed_action=0,
                false_with_hypotheses_alive=0, false_alive_counts=[], false_episodes=[], episode=0)
    out = dict(task=task[:4], mismatched_episodes=0, mismatched_probes=0, probes=0)
    if source == "records":
        data = load(name, condition, seed, arm)
        tasks = [([tuple(t) for t in e["targets"]], e["goals"], e["changed"], e["log"])
                 for e in data["episodes"]]
        probes = data["probes"]
    else:
        from stage11.study import training_scene
        tasks = []
        for index in range(dict(stable=150, change=180, alternate=180)[condition]):
            scene = training_scene(family, name, seed, index)
            tasks.append((list(scene.targets), list(scene.goals), law_b(condition, index), None))
        probes = []

    def run_probes(when):
        for p in (p for p in probes if p["when"] == when):
            copy = deepcopy(learner)
            copy.frozen = True
            if arm == "blank":
                copy = module.Learner(arm)
                copy.frozen = True
            log = drive(module, copy, family, [tuple(t) for t in p["targets"]], p["goals"],
                        p["changed"], 0, info)
            out["probes"] += 1
            out["mismatched_probes"] += log != p["log"]

    rows = []
    died_at = None
    last = (None, None)
    for index, (targets, goals, changed, recorded) in enumerate(tasks):
        if condition == "change" and index == 90:
            run_probes("before")
        info["episode"] = index
        new0, cur0 = learner.stats["new_contexts"], learner.current
        log = drive(module, learner, family, targets, goals, changed, 80, info)
        if recorded is not None:
            out["mismatched_episodes"] += log != recorded
        world = World(family, targets, goals, changed)
        for i, c, _ in log:
            world.act(i, c)
        rows.append(dict(success=world.done() and len(log) <= world.minimum() + 2,
                         new=learner.stats["new_contexts"] - new0, before=cur0,
                         after=learner.current))
        state = (learner.relations.no, learner.relations.yes)
        if died_at is None and arm == "baby" and state != last:
            last = state
            if alive_count(module, *state) == 0:
                died_at = index
    run_probes("end")
    run_probes("after")
    out.update({k: v for k, v in info.items() if k != "episode"})
    out["hypotheses_died_at_episode"] = died_at
    out["rows"] = rows
    out["stats"] = dict(learner.stats)
    out["state"] = final_state(module, learner, family, tasks[-1][2])
    if MODE == "frozen" and arm == "baby":
        saved = pickle.loads((RESULTS / "checkpoints" /
                              f"{name}-{condition}-{seed}-{arm}.pkl").read_bytes())
        out["checkpoint_equal"] = bool(
            saved.relations.no == learner.relations.no and saved.relations.yes == learner.relations.yes
            and saved.relations.some == learner.relations.some
            and [(c.own, c.confirmed) for c in saved.contexts] ==
            [(c.own, c.confirmed) for c in learner.contexts]
            and saved.belief == learner.belief and saved.current == learner.current
            and saved.arm == learner.arm)
    return out


if __name__ == "__main__":
    if MODE == "frozen":
        tasks = [(n, c, s, a, "records") for n in FAMILIES for c in CONDITIONS for s in SEEDS
                 for a in ARMS]
    elif MODE == "prefix":
        tasks = [(n, "alternate", s, a, "records") for n in FAMILIES for s in SEEDS
                 for a in ("baby",)]
        tasks += [(n, c, s, "baby", "generate") for n in ("alpha", "beta")
                  for c in ("alternate",) for s in range(30001, 30013)]
    elif MODE == "devfrozen":
        tasks = [(n, "alternate", s, a, "generate") for n in ("alpha", "beta")
                 for s in range(30001, 30013) for a in ("baby", "ablated", "conventional")]
    else:
        raise SystemExit("mode?")
    with ProcessPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(one, tasks, chunksize=2))
    (AUDIT / f"out_rerun_{MODE}.json").write_text(json.dumps(results) + "\n")
    print(MODE, len(results), "lifetimes",
          "episode mismatches", sum(r["mismatched_episodes"] for r in results),
          "probe mismatches", sum(r["mismatched_probes"] for r in results),
          "probes", sum(r["probes"] for r in results))
