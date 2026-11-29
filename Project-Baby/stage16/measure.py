"""Stage XVI measurements: one lifetime in which the choice law changes, or changes and returns.

`change`: 180 episodes, law B from episode 90, then 20 frozen unaffected probes.
`alternate`: 180 episodes, law B from 60 to 119, then the laws swap every 10 episodes.
An episode is affected if some choice it needs differs between the two laws.
"""
from copy import deepcopy

from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage14.learner import Testing
from stage15b.learner import Knowing
from stage16.learner import Returning

ARMS = dict(child=Testing, previous=Knowing, new=Returning)
CONDITIONS = ("change", "alternate")
LENGTH = 180
CHANGE_AT = 90
WINDOW = 10


def run(task, rules_for):
    name, condition, seed, arm = task
    rules = rules_for(name, seed)
    learner = ARMS[arm]("baby")
    episodes, seen, false_rules = [], set(), 0
    for index in range(LENGTH):
        scene = xii.training_scene(rules, name, seed, index)
        level = learner.level(scene) if arm != "child" else None
        row = xii.run_episode(learner, rules, scene, xii.changed_at(condition, index),
                              MAX_ACTIONS)
        if arm != "child":
            learner.finish(level, row["solved"], len(scene.targets))
        seen.add(xii.needed_set(rules, scene))
        false_rules += row["false_rules"]
        episodes.append((bool(row["affected"]), bool(row["success"]), len(row["log"])))
    probes = []
    if condition == "change":
        learner.relations.tier()
        for index in range(20):
            copy = deepcopy(learner)
            copy.frozen = True
            scene = xii.probe_scene(rules, name, seed, "unaffected", index, seen)
            probes.append(bool(xii.run_episode(copy, rules, scene, True, 0)["success"]))
    return dict(family=name, condition=condition, seed=seed, arm=arm, episodes=episodes,
                probes=probes, false_rules=int(false_rules),
                false_facts=xii.false_facts(rules, learner.relations))


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else None


def after_change(row):
    """Successes of the affected episodes after the change, in order."""
    return [ok for affected, ok, _ in row["episodes"][CHANGE_AT:] if affected]


def curve(rows):
    """Pooled success at the k-th affected episode after the change."""
    sequences = [after_change(r) for r in rows]
    longest = max(map(len, sequences), default=0)
    return [mean(s[k] for s in sequences if len(s) > k) for k in range(longest)]


def reaches(values, target=0.9):
    """First k (counting from 1) at which the mean of the last WINDOW values meets the target."""
    for k in range(WINDOW, len(values) + 1):
        if sum(values[k - WINDOW:k]) / WINDOW >= target - 1e-9:
            return k
    return None


def summarize(rows):
    """The five Stage XVI measures for one arm over the given rows."""
    change = [r for r in rows if r["condition"] == "change"]
    alternate = [r for r in rows if r["condition"] == "alternate"]
    first = [ok for r in change for affected, ok, _ in r["episodes"][CHANGE_AT:CHANGE_AT + 30]
             if affected]
    late = [ok for r in change for affected, ok, _ in r["episodes"][150:] if affected]
    returned = []
    for r in alternate:
        for start in xii.SWITCHES:
            hit = [ok for affected, ok, _ in r["episodes"][start:start + 10] if affected]
            if hit:
                returned.append(hit[0])
    own = sorted(reaches(after_change(r)) or 10 ** 6 for r in change)
    return dict(
        first_30=mean(first), first_30_n=len(first),
        needed_to_90=reaches(curve(change)) if change else None,
        median_lifetime_needed=own[len(own) // 2] if own else None,
        late=mean(late), late_n=len(late),
        on_return=mean(returned), returns=len(returned),
        unaffected_probes=mean(x for r in change for x in r["probes"]),
        false_knowledge=sum(r["false_rules"] + r["false_facts"] for r in rows))


def checks(new):
    """The handoff's Stage XVI targets, judged on the new learner."""
    return dict(
        A1_first_30=bool(new["first_30"] is not None and new["first_30"] >= 0.75),
        A2_needed_to_90=bool(new["needed_to_90"] is not None and new["needed_to_90"] <= 15),
        A3_late=bool(new["late"] is not None and new["late"] >= 0.95),
        A4_on_return=bool(new["on_return"] is not None and new["on_return"] >= 0.85),
        A5_unaffected=bool(new["unaffected_probes"] is not None
                           and new["unaffected_probes"] >= 0.95),
        A6_no_false_knowledge=new["false_knowledge"] == 0)
