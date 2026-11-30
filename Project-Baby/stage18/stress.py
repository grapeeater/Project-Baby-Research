"""Measurements that are reported and not judged: where facts observed in the wrong world end up,
and whether inside one world she is still the Stage XVII learner. Used on used worlds in
development and on the fresh worlds in the registered run.

The learner is never told the world. Here each memory is assigned the world she was in when it was
created, and after every learning task every memory is checked against that world's true rules.
This is stricter than the registered false-knowledge row, which lets a memory be explained by any
world she has visited.
"""
from stage17.learner import Planning
from stage17.world import run_episode
from stage18.learner import Persisting
from stage18.measure import longest_run
from stage18.run import (Truth, false_in, frozen, probe_scenes, scene_for, train)

SCHEDULES = ("plain", "short", "flicker", "twin")


class Twin:
    """The adversarial world: A's choices with B's prerequisites and locks."""
    def __init__(self, a, b):
        self.right, self.requires = a.right, b.requires
        if getattr(b, "locks", None):
            self.locks = b.locks


def schedule(kind):
    """(world index, tasks) pairs. Worlds 0-3 are A, B, C, D; 4 is A's twin."""
    if kind == "plain":
        return [(w, 120) for w in (0, 1, 2, 0, 3)]
    if kind == "short":
        return [(w, 12) for _ in range(8) for w in (0, 1, 2)]
    if kind == "flicker":
        return [(0, 60), (1, 60)] + [(w, 3) for _ in range(20) for w in (0, 1)] + [(0, 60), (1, 60)]
    return [(0, 90), (4, 60), (0, 60), (4, 60)]


def misfiling(four, labels, seed, kind):
    """One lifetime under one schedule. `four` are A, B, C, D."""
    worlds = list(four) + [Twin(four[0], four[1])]
    labels = list(labels) + [f"{labels[0]}|{labels[1]}"]
    truths = [Truth(rules) for rules in worlds]
    learner = Persisting("baby")
    owner = []
    seen = [set() for _ in worlds]
    kept_trace, working_trace, dropped = [], [], False
    for visit, (w, count) in enumerate(schedule(kind)):
        for index in range(count):
            forgot = learner.events.count("forgot")
            train(learner, worlds[w], scene_for(worlds[w], labels[w], seed, f"{kind}{visit}", index),
                  seen[w])
            if not owner:
                owner.append(w)
            if learner.events.count("forgot") != forgot:
                dropped = True          # memories renumber: owners can no longer be followed
            while len(owner) < len(learner.worlds):
                owner.append(w)
            if dropped:
                continue
            kept = []
            for i, memory in enumerate(learner.worlds):
                if not learner.searching and i == learner.home:
                    memory = learner.confirmed
                    if memory is None:
                        continue
                kept.append(false_in(truths[owner[i]], memory))
            kept_trace.append(sum(kept))
            notes = []
            if learner.searching:
                search = learner.searching
                notes.append(min(false_in(t, search["scratch"]) for t in truths))
                notes.append(false_in(truths[owner[search["left"][0]]], search["left"][1]))
            else:
                notes.append(false_in(truths[owner[learner.home]], learner.worlds[learner.home]))
            working_trace.append(sum(notes))
    final = [false_in(truths[owner[i]], memory) for i, memory in enumerate(learner.worlds)]
    return dict(sets=list(labels[:3]), seed=seed, kind=kind, tasks=len(kept_trace),
                memories=len(learner.worlds), owners=owner, memory_dropped=dropped,
                final_false=final, kept_peak=max(kept_trace),
                kept_longest=longest_run(kept_trace), kept_end=kept_trace[-1],
                working_peak=max(working_trace), working_longest=longest_run(working_trace))


def misfiling_summary(rows):
    out = {}
    for kind in SCHEDULES:
        mine = [r for r in rows if r["kind"] == kind]
        if not mine:
            continue
        out[kind] = dict(
            lifetimes=len(mine),
            ever_false_in_kept=sum(r["kept_peak"] > 0 for r in mine),
            ending_corrupted=sum(r["kept_end"] > 0 for r in mine),
            kept_false_peak=max(r["kept_peak"] for r in mine),
            kept_false_longest_tasks=max(r["kept_longest"] for r in mine),
            notes_false_peak=max(r["working_peak"] for r in mine),
            notes_false_longest_tasks=max(r["working_longest"] for r in mine),
            memory_dropped=sum(r["memory_dropped"] for r in mine))
    return out


def single_world(rules, name, seed, count=150):
    """Inside one world: every learning action, every stored fact, then twenty unseen questions
    with their stated confidence, against the Stage XVII learner."""
    old, new = Planning("baby"), Persisting("baby")
    seen, other = set(), set()
    first = None
    for index in range(count):
        scene = scene_for(rules, name, seed, "identity", index)
        a = train(old, rules, scene, seen)["log"]
        b = train(new, rules, scene, other)["log"]
        if a != b and first is None:
            first = index
    facts = (old.relations.yes == new.relations.yes and old.relations.no == new.relations.no
             and old.locking.yes == new.locking.yes and old.locking.no == new.locking.no)
    questions = 0
    for scene in probe_scenes(rules, name, seed, seen):
        pair = []
        for learner in (old, new):
            mine = frozen(learner)
            level = mine.level(scene)
            stated = mine.stated(level, len(scene.targets))
            pair.append((level, round(float(stated), 9),
                         run_episode(mine, rules, scene, False, 0)["log"]))
        questions += pair[0] != pair[1]
    return dict(name=name, seed=seed, first_different_task=first, same_facts=bool(facts),
                different_questions=questions, memories=len(new.worlds))
