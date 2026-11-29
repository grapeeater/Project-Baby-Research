"""Stage XVb measurements: the Stage XV lifetime, with the registered Stage XV rows."""
from copy import deepcopy

from stage11.env import MAX_ACTIONS, Episode, closure
from stage12 import study as xii
from stage12.learner import pair_id
from stage14.learner import Testing
from stage15 import measure as xv
from stage15.learner import HIGH, Settling
from stage15b.learner import Knowing

ARMS = dict(child=Testing, previous=Settling, new=Knowing)


def run(task):
    """As stage15.measure.run, with three arms. `previous` is the frozen Stage XV learner."""
    name, seed, arm = task
    rules = xv.family(name, seed)
    learner = ARMS[arm]("baby")
    states = arm != "child"
    seen, failed, false_rules = set(), 0, 0
    chances, tested = {}, {}
    for index in range(xv.EPISODES):
        scene = xii.training_scene(rules, name, seed, index)
        learner.start(scene)
        here = set()          # false beliefs held now that this scene could disprove
        for t in scene.targets:
            for u in scene.targets:
                if t != u and learner.relations.probability(t, u) > 0.5 \
                        and not rules.requires(t, u):
                    here.add((pair_id(t, u), t, u))
        level = learner.level(scene) if states else None
        episode = Episode(rules, scene, False)
        attempted, clean = set(), True
        for _ in range(MAX_ACTIONS):
            before = tuple(episode.dials)
            action = learner.choose(before)
            if action is None:
                break
            i = action[0]
            for j in range(len(before)):
                if j != i and before[j] < 2 and before[i] == 0:
                    attempted.add((scene.targets[i], scene.targets[j]))
            testing = getattr(learner, "challenge", None) is not None
            advanced = episode.step(action)
            learner.observe(before, action, advanced)
            false_rules += sum(not mask >> rules.right(False, step, attrs) & 1
                               for step, attrs, mask in learner.written)
            failed += not advanced
            clean &= advanced or testing
            if episode.solved():
                break
        if arm == "previous":
            learner.learn_calibration(level, episode.solved() and clean, len(scene.targets))
        elif arm == "new":
            learner.finish(level, episode.solved(), len(scene.targets))
        for pair, t, u in here:
            if pair not in tested:
                chances[pair] = chances.get(pair, 0) + 1
                if (t, u) in attempted:
                    tested[pair] = chances[pair]
        seen.add(xii.needed_set(rules, scene))
    learner.relations.tier()
    probes = []
    for kind in ("compose", "trap"):
        for index in range(20):
            copy = deepcopy(learner)
            copy.frozen = True
            scene = xii.probe_scene(rules, name, seed, kind, index, seen)
            copy.start(scene)
            confident = copy.confident(scene)
            level = copy.level(scene) if states else (HIGH if confident else 0)
            stated = copy.stated(level, len(scene.targets)) if states else None
            unpractised = bool(states and not copy.record[level])
            need = closure(rules, scene.targets, scene.goals)
            links = [pair_id(scene.targets[i], scene.targets[j]) for i in need for j in need
                     if i != j and rules.requires(scene.targets[i], scene.targets[j])]
            row = xii.run_episode(copy, rules, scene, False, 0)
            probes.append(dict(success=row["success"], level=level, stated=stated,
                               unpractised=unpractised, actions=row["log"],
                               links_proven=all(p in learner.relations.yes for p in links)))
    return dict(family=name, seed=seed, arm=arm, wrong=xv.wrong_beliefs(rules, learner),
                failed_per_episode=failed / xv.EPISODES, false_rules=int(false_rules),
                false_facts=xii.false_facts(rules, learner.relations),
                testable=len(chances), by_third=sum(1 for v in tested.values() if v <= 3),
                open_after_three=sum(1 for p, n in chances.items()
                                     if n >= 3 and tested.get(p, 99) > 3),
                probes=probes)


def summarize(rows, unreachable):
    """The Stage XV summary for each arm, plus calibration views that are reported only."""
    by = {a: [r for r in rows if r["arm"] == a] for a in ARMS}
    out = xv.summarize(by["child"] + by["new"], unreachable)
    renamed = [dict(r, arm="new") for r in by["previous"]]
    out["previous"] = xv.summarize(by["child"] + renamed, unreachable)["new"]
    for arm in ("previous", "new"):
        probes = [(r["family"], p) for r in by[arm] for p in r["probes"]]

        def view(chosen):
            return dict(n=len(chosen), stated=sum(p["stated"] for p in chosen) / len(chosen),
                        actual=sum(p["success"] for p in chosen) / len(chosen))

        bins = {}
        for low in (0.0, 0.2, 0.4, 0.6, 0.8):
            chosen = [p for _, p in probes
                      if low <= p["stated"] and (p["stated"] < low + 0.2 or low == 0.8)]
            if chosen:
                bins[f"{low:.1f}"] = view(chosen)
        worlds = {}
        for name, p in probes:
            worlds.setdefault(f"{name}/{p['level']}", []).append(p)
        out[arm]["by_stated_number"] = bins
        out[arm]["by_world_and_level"] = {k: view(v) for k, v in sorted(worlds.items())}
        out[arm]["unpractised_probes"] = sum(p["unpractised"] for _, p in probes)
    return out


def same_behaviour(rows):
    """Did `new` act exactly as `previous` did on every lifetime?"""
    def acts(r):
        return (r["wrong"], r["failed_per_episode"], r["false_rules"], r["false_facts"],
                r["by_third"], r["open_after_three"], [p["actions"] for p in r["probes"]])

    previous = {(r["family"], r["seed"]): acts(r) for r in rows if r["arm"] == "previous"}
    return all(acts(r) == previous[r["family"], r["seed"]] for r in rows if r["arm"] == "new")
