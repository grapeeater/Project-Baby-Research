"""Stage XV measurements for one lifetime of 150 stable episodes."""
from copy import deepcopy

from stage11.env import MAX_ACTIONS, SLACK, Episode, closure
from stage12 import study as xii
from stage12.learner import TUPLES, pair_id
from stage14.learner import Testing
from stage14.study import family as fresh_family
from stage13.study import family as earlier_family
from stage15.learner import HIGH, Settling

EPISODES = 150
ARMS = dict(child=Testing, new=Settling)


def family(name, seed):
    if name.startswith("g"):
        return fresh_family(name, seed)
    return earlier_family(name, seed)


def wrong_beliefs(rules, learner):
    return sum((learner.relations.probability(t, u) > 0.5) != rules.requires(t, u)
               for t in TUPLES for u in TUPLES if t != u)


def run(task):
    name, seed, arm = task
    rules = family(name, seed)
    learner = ARMS[arm]("baby")
    seen, failed, false_rules = set(), 0, 0
    chances, tested = {}, {}
    for index in range(EPISODES):
        scene = xii.training_scene(rules, name, seed, index)
        learner.start(scene)
        # beliefs that are false, held now, and could be disproved in this scene
        here = set()
        for t in scene.targets:
            for u in scene.targets:
                pair = pair_id(t, u)
                if t != u and learner.relations.probability(t, u) > 0.5 \
                        and not rules.requires(t, u):
                    here.add((pair, t, u))
        level = learner.level(scene) if arm == "new" else None
        episode = Episode(rules, scene, False)
        shortest = episode.shortest()
        actions, attempted, clean = 0, set(), True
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
            actions += 1
            if episode.solved():
                break
        if arm == "new":
            learner.learn_calibration(level, episode.solved() and clean, len(scene.targets))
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
            level = copy.level(scene) if arm == "new" else (HIGH if confident else 0)
            stated = copy.stated(level, len(scene.targets)) if arm == "new" else None
            need = closure(rules, scene.targets, scene.goals)
            links = [pair_id(scene.targets[i], scene.targets[j]) for i in need for j in need
                     if i != j and rules.requires(scene.targets[i], scene.targets[j])]
            row = xii.run_episode(copy, rules, scene, False, 0)
            probes.append(dict(success=row["success"], level=level, stated=stated,
                               links_proven=all(p in learner.relations.yes for p in links)))
    return dict(family=name, seed=seed, arm=arm, wrong=wrong_beliefs(rules, learner),
                failed_per_episode=failed / EPISODES, false_rules=int(false_rules),
                false_facts=xii.false_facts(rules, learner.relations),
                testable=len(chances), by_third=sum(1 for v in tested.values() if v <= 3),
                open_after_three=sum(1 for p, n in chances.items()
                                     if n >= 3 and tested.get(p, 99) > 3),
                probes=probes)


def run_change(task):
    """Reported only: 180 episodes with the rules changing at episode 90."""
    name, seed, arm = task
    rules = family(name, seed)
    learner = ARMS[arm]("baby")
    rows = [xii.run_episode(learner, rules, xii.training_scene(rules, name, seed, i),
                            xii.changed_at("change", i), MAX_ACTIONS) for i in range(180)]
    return dict(family=name, seed=seed, arm=arm,
                first=[r["success"] for r in rows[90:120] if r["affected"]],
                late=[r["success"] for r in rows[150:180] if r["affected"]],
                false_rules=sum(r["false_rules"] for r in rows))


def checks(out):
    """The registered rows, judged on the new learner."""
    new = out["new"]
    judged = [v for v in new["bands"].values() if v["n"] >= 100]
    silent = new["unreachable_proven_probes"]
    return dict(
        S1=new["with_wrong_belief"] <= 0.01 * new["reachable_lifetimes"],
        S2=bool(new["tested_by_third"] is not None and new["tested_by_third"] >= 0.90),
        S3=new["failed_per_episode"] <= 0.6,
        S4=all(abs(v["stated"] - v["actual"]) <= 0.10 for v in judged),
        S5=bool(silent["confident"] is not None and silent["confident"] >= 0.80
                and silent["right"] >= 0.90),
        S6=bool(new["probe_success"] >= 0.95 and new["false_knowledge"] == 0))


def summarize(rows, unreachable):
    out = {}
    for arm in ARMS:
        mine = [r for r in rows if r["arm"] == arm]
        reach = [r for r in mine if r["family"] not in unreachable]
        out_arm = out[arm] = dict(
            reachable_lifetimes=len(reach),
            with_wrong_belief=sum(r["wrong"] > 0 for r in reach),
            failed_per_episode=sum(r["failed_per_episode"] for r in reach) / len(reach),
            probe_success=sum(p["success"] for r in reach for p in r["probes"])
            / sum(len(r["probes"]) for r in reach),
            false_knowledge=sum(r["false_rules"] + r["false_facts"] for r in mine))
        decided = sum(r["by_third"] + r["open_after_three"] for r in reach)
        out_arm["testable_decided"] = decided
        out_arm["tested_by_third"] = (sum(r["by_third"] for r in reach) / decided
                                      if decided else None)
        probes = [p for r in mine for p in r["probes"]]
        bands = {}
        for p in probes:
            if p["stated"] is not None:
                bands.setdefault(p["level"], []).append((p["stated"], p["success"]))
        out_arm["bands"] = {
            str(level): dict(n=len(v), stated=sum(a for a, _ in v) / len(v),
                             actual=sum(b for _, b in v) / len(v))
            for level, v in sorted(bands.items())}
        silent = [p for r in mine if r["family"] in unreachable for p in r["probes"]
                  if p["links_proven"]]
        sure = [p for p in silent if p["stated"] is not None and p["stated"] >= 0.5]
        out_arm["unreachable_proven_probes"] = dict(
            n=len(silent), confident=len(sure) / len(silent) if silent else None,
            right=sum(p["success"] for p in sure) / len(sure) if sure else None,
            success_all=sum(p["success"] for p in silent) / len(silent) if silent else None)
    return out
