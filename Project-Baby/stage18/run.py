"""The Stage XVIII lifetime, shared by development and the registered run.

A lifetime visits worlds A, B, C, A again, then D, with no label. D has A's prerequisite and lock
rules and a choice rule of its own. Each world has a lock rule, so the whole Stage XVII world is in
play. Nothing here reads which world it is except the measurements.
"""
from copy import copy, deepcopy
from random import Random

from accounting import resident_bytes
from stage11.env import MAX_ACTIONS
from stage12.learner import TUPLES, library_bytes
from stage13.learner import term_bytes
from stage17 import tasks
from stage17.learner import Planning
from stage17.world import locks, run_episode
from stage18.forms import atom_bytes
from stage18.learner import Persisting

VISIT = 120
PROBES = 20
TRANSFER = 30                       # D tasks over which the transfer curves are drawn
FIRST_RETURN = 10
SETTLING = 5                        # tasks of a visit not counted against wrong-world actions
MEASURE_EVERY = 20                  # training tasks between memory measurements
ORDER = (0, 1, 2, 0, 3)             # A, B, C, A, D


class Transfer:
    """D: A's prerequisites and locks with another choice rule."""
    def __init__(self, a, x):
        self.requires, self.right = a.requires, x.right
        if getattr(a, "locks", None):
            self.locks = a.locks


def frozen(learner):
    out = copy(learner)
    out.frozen = True
    return out


def scene_for(rules, name, seed, phase, index):
    scene = tasks.training(rules, Random(f"xviii-train/{name}/{seed}/{phase}/{index}"))
    if scene is None:
        raise RuntimeError(f"No training scene for {name} {seed} {phase} {index}")
    return scene


def train(learner, rules, scene, seen):
    """One learning task. Returns the episode row."""
    level = learner.level(scene)
    row = run_episode(learner, rules, scene, False, MAX_ACTIONS)
    learner.finish(level, row["solved"], len(scene.targets))
    seen.add(tasks.key(rules, scene.targets, scene.goals[0]))
    return row


def probe_scenes(rules, name, seed, seen):
    """Unseen 3-5 target tasks. The same scenes whenever the same set has been seen."""
    out = []
    for index in range(PROBES):
        scene = tasks.short(rules, Random(f"xviii-probe/{name}/{seed}/{index}"), seen, index)
        if scene is not None:
            out.append(scene)
    return out


def probe(learner, rules, scenes):
    """(share solved in persistent context, share solved strictly, action logs of both). Strictly,
    a separate frozen copy answers each question. In persistent context each question also gets a
    separate frozen copy, which is told only which of her memories earlier questions showed to be
    this world (CLARIFICATION.md)."""
    strict = carried = 0
    logs = dict(carried=[], strict=[])
    known = None
    for scene in scenes:
        row = run_episode(frozen(learner), rules, scene, False, 0)
        strict += row["success"]
        logs["strict"].append(row["log"])
        if isinstance(learner, Persisting):
            mine = frozen(learner)
            mine.identified = known
            row = run_episode(mine, rules, scene, False, 0)
            known = mine.keep_context()
        carried += row["success"]
        logs["carried"].append(row["log"])
    return carried / len(scenes), strict / len(scenes), logs


# ---- what is stored, checked against the truth ----------------------------------------
class Truth:
    """A world's rules written out once, so stored facts can be checked after every task."""
    def __init__(self, rules):
        every = [(i * 64 + j, t, u) for i, t in enumerate(TUPLES) for j, u in enumerate(TUPLES)]
        self.relations = frozenset(p for p, t, u in every if t != u and rules.requires(t, u))
        self.locking = frozenset(p for p, t, u in every if locks(rules, t, u))
        self.right = {(step, t): rules.right(False, step, t) for step in (0, 1) for t in TUPLES}


def false_in(truth, memory):
    """Stored facts of one memory that are untrue in a world: prerequisites, locks, choices."""
    bad = 0
    for kind in ("relations", "locking"):
        relation, real = memory[kind], getattr(truth, kind)
        bad += len(relation.yes - real) + len(relation.no & real)
        bad += sum(not group & real for group in relation.some)
    for context in memory["contexts"]:
        bad += sum(not mask >> truth.right[key] & 1 for key, mask in context.own.items())
    return int(bad)


def memories(learner):
    """(kept memories, every memory including working notes)."""
    if not isinstance(learner, Persisting):
        whole = [dict(relations=learner.relations, locking=learner.locking,
                      contexts=learner.contexts)]
        return whole, whole
    searching = learner.searching
    working = list(learner.worlds) + ([searching["scratch"], searching["left"][1]]
                                      if searching else [])
    kept = [m for i, m in enumerate(learner.worlds)
            if searching or i != learner.home or learner.confirmed is None]
    if not searching and learner.confirmed is not None:
        kept.append(learner.confirmed)
    return kept, working


def false_total(learner, truths, which):
    """Facts no single visited world can account for, summed over memories. which: 0 kept,
    1 everything including working notes."""
    return sum(min(false_in(truth, m) for truth in truths) for m in memories(learner)[which])


def written_out(memory):
    """One memory's stored facts as plain lists, for checking without the learner."""
    def facts(relation):
        return dict(yes=sorted(map(int, relation.yes)), no=sorted(map(int, relation.no)),
                    some=[sorted(map(int, group)) for group in relation.some])

    return dict(relations=facts(memory["relations"]), locking=facts(memory["locking"]),
                choices=[sorted([int(step), list(attrs), int(mask)]
                                for (step, attrs), mask in context.own.items())
                         for context in memory["contexts"]])


def learned_bytes(learner):
    return int(resident_bytes(learner) + library_bytes() + term_bytes() + atom_bytes())


# ---- one lifetime ---------------------------------------------------------------------
def lifetime(worlds, names, seed, arm, curves=True):
    """arm: new (Persisting), previous (Stage XVII learner, one memory), wiped (a new learner at
    every switch). Returns the record of every visit."""
    truths = [Truth(rules) for rules in worlds]
    make = Persisting if arm in ("new", "wiped") else Planning
    learner = make("baby")
    seen = [set() for _ in worlds]
    owner, visits, probes_a, peak = {}, [], None, 0
    for visit, w in enumerate(ORDER):
        rules, name = worlds[w], names[w]
        visited = [truths[i] for i in sorted(set(ORDER[:visit + 1]))]
        if arm == "wiped" and visit:
            learner = make("baby")
        entry = dict(world=w)

        def examine(key, where):
            entry[key], entry[key + "_strict"], entry[key + "_logs"] = probe(learner, where,
                                                                             probes_a)

        if visit == 3:                              # back in A, before any practice
            examine("probes_before", rules)
        if visit == 4 and curves:
            entry.update(transfer_curve(learner, worlds, names, seed, arm, seen))
        row_success, logs, wrong, actions = [], [], 0, 0
        kept_trace, working_trace = [], []
        stayed = {}
        for index in range(VISIT):
            scene = scene_for(rules, name, seed, visit, index)
            row = train(learner, rules, scene, seen[w])
            row_success.append(int(row["success"]))
            logs.append(row["log"])
            used = learner.acting if isinstance(learner, Persisting) else 0
            if used is not None:
                if index >= SETTLING:
                    wrong += len(row["log"]) * (owner.get(used, w) != w)
                stayed[used] = stayed.get(used, 0) + 1
            if index >= SETTLING:
                actions += len(row["log"])
            kept_trace.append(false_total(learner, visited, 0))
            working_trace.append(false_total(learner, visited, 1))
            if index % MEASURE_EVERY == MEASURE_EVERY - 1:
                peak = max(peak, learned_bytes(learner))
        for used, count in stayed.items():
            if used not in owner and count > VISIT / 2:
                owner[used] = w
        entry.update(success=row_success, logs=logs, wrong_actions=wrong, actions=actions,
                     false_kept=max(kept_trace), false_kept_trace=kept_trace,
                     false_working=max(working_trace), false_working_trace=working_trace,
                     false_at_end=working_trace[-1],
                     memories=len(learner.worlds) if isinstance(learner, Persisting) else 1)
        if visit == 0:
            probes_a = probe_scenes(rules, name, seed, seen[0])
            examine("probes_after", rules)
        if visit == 2:                              # A's probes after learning B and C
            examine("a_probes", worlds[0])
        visits.append(entry)
    kept, working = memories(learner)
    return dict(sets=list(names), seed=seed, arm=arm, visits=visits,
                bytes=max(peak, learned_bytes(learner)),
                final=dict(kept=[written_out(m) for m in kept],
                           working=[written_out(m) for m in working]))


def transfer_curve(learner, worlds, names, seed, arm, seen):
    """probe() on D's questions after 0..TRANSFER learning tasks in D. The learner being judged
    (new, previous) and the ceiling (truth) go on from what they have; otherwise a new learner."""
    mine = deepcopy(learner) if arm in ("new", "previous", "truth") else Persisting("baby")
    mine_seen = set(seen[3])
    scenes = probe_scenes(worlds[3], names[3], seed, mine_seen)
    points, training = [probe(mine, worlds[3], scenes)], []
    for index in range(TRANSFER):
        scene = scene_for(worlds[3], names[3], seed, "curve", index)
        training.append(train(mine, worlds[3], scene, mine_seen)["log"])
        points.append(probe(mine, worlds[3], scenes))
    curve, strict, logs = map(list, zip(*points))
    truths = [Truth(rules) for rules in worlds if rules is not None]
    return dict(curve=curve, curve_strict=strict, curve_logs=logs, curve_training=training,
                curve_false_kept=false_total(mine, truths, 0))


def knowing(rules):
    """The ceiling learner: the Stage XVII learner handed the true prerequisite and lock rule for
    every pair of targets, and nothing about choices."""
    learner = Planning("baby")
    truth = Truth(rules)
    for relation, real in ((learner.relations, truth.relations), (learner.locking, truth.locking)):
        relation.yes = set(real)
        relation.no = {p for p in range(4096) if p % 65 and p not in real}
    return learner


def ceiling(worlds, names, seed):
    """The D curve of the ceiling learner. It has not been in any other world."""
    drawn = transfer_curve(knowing(worlds[3]), worlds, names, seed, "truth",
                           [set() for _ in worlds])
    return dict(sets=list(names), seed=seed, arm="truth", **drawn)
