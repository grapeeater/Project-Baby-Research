"""The Stage XVIII-b lifetime and switching schedules, with a record that can be replayed in full.

The lifetime, tasks, examinations and arms are those of Stage XVIII (stage18/run.py). Added:

- after every learning task, which memory it was acted from and what changed in established
  knowledge and in what she only supposes (new learner);
- A's questions answered by A's own memory alone, chosen by the examiner (P4);
- questions answered with established knowledge alone, so that protecting memory by
  establishing nothing cannot pass;
- the switching schedules: after three worlds are learned, fast switching; fast switching from
  birth; and a twin world.

Nothing here reads which world it is except the measurements.
"""
from copy import copy

from stage17 import tasks
from stage17.learner import Planning
from stage17.world import run_episode
from stage18.learner import Persisting
from stage18.run import (MEASURE_EVERY, ORDER, TRANSFER, VISIT, Truth, frozen, learned_bytes,
                         probe, probe_scenes, scene_for, train, transfer_curve)
from stage18.stress import Twin
from stage18b.facts import Stream, facts_of
from stage18b.learner import Verified, fork

SCHEDULES = ("protect", "cycle6", "cycle12", "twin")
NEW = Verified


def schedule(kind):
    """[(world, tasks, examine every world seen after this visit?)]. Worlds 0-2 are A, B, C and
    3 is A's twin (A's choices with B's prerequisites and locks)."""
    if kind in ("cycle6", "cycle12"):
        length = int(kind[5:])
        return [(w, length, False) for _ in range(96 // length) for w in (0, 1, 2)]
    if kind == "protect":
        fast = [(w, n, False) for n, rounds in ((6, 4), (12, 2), (3, 4))
                for _ in range(rounds) for w in (0, 1, 2)]
        fast[-1] = (fast[-1][0], fast[-1][1], True)
        return [(0, 120, False), (1, 120, False), (2, 120, True)] + fast
    if kind == "twin":
        return [(0, 90, True), (3, 60, False), (0, 60, True), (3, 60, False), (0, 30, True)]
    raise ValueError(kind)


def stored(learner):
    """(established {name: facts}, supposed-or-established {name: facts}) of the new learner."""
    kept = {str(i): facts_of(m) for i, m in zip(learner.ids, learner.core)}
    held = {str(i): facts_of(m) for i, m in zip(learner.ids, learner.worlds)}
    if learner.searching:
        held["scratch"] = facts_of(learner.searching["scratch"])
        held["left"] = facts_of(learner.searching["left"][1])
    return kept, held


class Recorder:
    def __init__(self):
        self.kept, self.held = Stream(), Stream()
        self.out = dict(acted=[], established=[], supposed=[])

    def task(self, learner):
        if not isinstance(learner, Verified):
            self.out["acted"].append(learner.acting if isinstance(learner, Persisting) else 0)
            return
        kept, held = stored(learner)
        self.out["acted"].append(learner.acted)
        self.out["established"].append(self.kept.step(kept))
        self.out["supposed"].append(self.held.step(held))


def established_only(learner):
    """A copy holding the established part of every memory and nothing unverified."""
    mine = copy(learner)
    mine.worlds = [fork(m) for m in learner.core]
    mine.searching, mine.confirmed = None, None
    return mine


def core_questions(rules, name, seed, seen):
    return probe_scenes(rules, name + "/core", seed, seen)


def core_exam(learner, worlds, questions):
    """{world: result} of each world's questions answered with established knowledge only."""
    alone = established_only(learner)
    out = {}
    for w in sorted(questions):
        share, strict, logs = probe(alone, worlds[w], questions[w])
        out[str(w)] = dict(share=share, strict=strict, logs=logs)
    return out


def own_questions(rules, name, seed, seen):
    """A second set of A's questions, for A's own memory."""
    return probe_scenes(rules, name + "/own", seed, seen)


def own_memory_exam(learner, serial, rules, scenes):
    """A's questions answered by the one memory with this serial and nothing else."""
    solved, logs = 0, []
    index = learner.ids.index(serial) if serial in learner.ids else None
    for scene in scenes:
        mine = frozen(learner)
        mine.worlds = [learner.worlds[index]] if index is not None else [mine._new_memory()]
        mine.searching, mine.home, mine.identified = None, 0, 0
        row = run_episode(mine, rules, scene, False, 0)
        solved += row["success"]
        logs.append(row["log"])
    return solved / len(scenes), logs


# ---- the lifetime ----------------------------------------------------------------------
def lifetime(worlds, names, seed, arm, make=None, curves=True):
    """arm: new, previous (the Stage XVIII learner), wiped (a new learner at every switch)."""
    make = make or (Persisting if arm == "previous" else NEW)
    learner = make("baby")
    seen = [set() for _ in worlds]
    visits, peak = [], 0
    probes_a = own_a = serial_a = None
    asked = {}                      # questions for established knowledge alone, by world
    record = Recorder()
    for visit, w in enumerate(ORDER):
        rules, name = worlds[w], names[w]
        if arm == "wiped" and visit:
            learner, record = make("baby"), Recorder()
        entry = dict(world=w)

        def examine(key, where):
            entry[key], entry[key + "_strict"], entry[key + "_logs"] = probe(learner, where,
                                                                             probes_a)

        def examine_own(key):
            if arm == "new":
                entry[key], entry[key + "_logs"] = own_memory_exam(learner, serial_a, worlds[0],
                                                                   own_a)

        if visit == 3:
            examine("probes_before", rules)
        if visit == 4 and curves:
            # the learner new to D is a new learner of the kind being judged
            who = make("baby") if arm == "wiped" else learner
            entry.update(transfer_curve(who, worlds, names, seed,
                                        "previous" if arm == "previous" else "new", seen))
        record.out = dict(acted=[], established=[], supposed=[])
        success, logs = [], []
        for index in range(VISIT):
            scene = scene_for(rules, name, seed, visit, index)
            row = train(learner, rules, scene, seen[w])
            success.append(int(row["success"]))
            logs.append(row["log"])
            record.task(learner)
            if index % MEASURE_EVERY == MEASURE_EVERY - 1:
                peak = max(peak, learned_bytes(learner))
        entry.update(success=success, logs=logs, **record.out,
                     memories=len(learner.worlds) if isinstance(learner, Persisting) else 1)
        if arm == "new" and visit < 3:
            asked[w] = core_questions(rules, name, seed, seen[w])
        if arm == "new" and visit in (0, 2):
            entry["core_exams"] = core_exam(learner, worlds, asked)
        if visit == 0:
            probes_a = probe_scenes(rules, name, seed, seen[0])
            examine("probes_after", rules)
            if arm == "new":
                own_a = own_questions(rules, name, seed, seen[0])
                serials = [a for a in record.out["acted"] if a is not None]
                serial_a = max(set(serials), key=serials.count)
                examine_own("own_after")
        if visit == 2:
            examine("a_probes", worlds[0])
            examine_own("own_later")
        visits.append(entry)
    return dict(sets=list(names), seed=seed, arm=arm, visits=visits,
                bytes=max(peak, learned_bytes(learner)))


# ---- the switching schedules -----------------------------------------------------------
def switching(worlds, names, seed, kind, make=None):
    """`worlds` are A, B, C and A's twin."""
    learner = (make or NEW)("baby")
    seen = [set() for _ in worlds]
    probes, asked, visits, peak = {}, {}, [], 0
    record = Recorder()
    for number, (w, count, look) in enumerate(schedule(kind)):
        record.out = dict(acted=[], established=[], supposed=[])
        success, logs = [], []
        for index in range(count):
            scene = scene_for(worlds[w], names[w], seed, f"{kind}{number}", index)
            row = train(learner, worlds[w], scene, seen[w])
            success.append(int(row["success"]))
            logs.append(row["log"])
            record.task(learner)
        entry = dict(world=w, success=success, logs=logs, **record.out)
        if w not in probes:
            probes[w] = probe_scenes(worlds[w], names[w], seed, seen[w])
            asked[w] = core_questions(worlds[w], names[w], seed, seen[w])
        if look:
            entry["exams"] = {}
            for v in sorted(probes):
                share, strict, shown = probe(learner, worlds[v], probes[v])
                entry["exams"][str(v)] = dict(share=share, strict=strict, logs=shown)
        if look or number == len(schedule(kind)) - 1:
            entry["core_exams"] = core_exam(learner, worlds, asked)
        visits.append(entry)
        peak = max(peak, learned_bytes(learner))
    return dict(sets=list(names), seed=seed, kind=kind, visits=visits, bytes=peak)


__all__ = ["lifetime", "switching", "schedule", "SCHEDULES", "Twin", "Truth", "Planning", "tasks",
           "TRANSFER", "VISIT", "ORDER"]
