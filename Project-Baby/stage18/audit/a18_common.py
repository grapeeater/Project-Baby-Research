"""Stage XVIII audit helpers. Physics, task search and fact checks are the audit's own
(stage17/audit/audit_common.py); only the learner, the task generators and the sealed worlds are
imported from the stages."""
import hashlib
import importlib
import sys
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "stage17" / "audit")); sys.path.insert(0, str(HERE))
import audit_common as A  # noqa: E402
from audit_common import TOP, TUP, closure, drive, lk, shortest  # noqa: E402,F401

ORDER = (0, 1, 2, 0, 3)


class D:
    """A's prerequisites and locks with X's choices (written here, not imported)."""
    def __init__(self, a, x):
        self.requires, self.locks, self.right = a.requires, a.locks, x.right


def fam(name, seed):
    return importlib.import_module("stage18.sealed." + name).Family(seed)


def worlds_for(names, seed):
    """names: A, B, C, X. Returns (rules for A, B, C, D), labels as the study names them."""
    made = [fam(n, seed) for n in names]
    return made[:3] + [D(made[0], made[3])], list(names[:3]) + [f"{names[0]}+{names[3]}"]


class Table:
    """A world's rules as sets, by the audit's own enumeration."""
    def __init__(self, rules):
        self.req = {i * 64 + j for i, t in enumerate(TUP) for j, u in enumerate(TUP) if t != u and rules.requires(t, u)}
        self.lock = {i * 64 + j for i, t in enumerate(TUP) for j, u in enumerate(TUP) if lk(rules, t, u)}
        self.right = {(s, t): rules.right(False, s, t) for s in (0, 1) for t in TUP}


def false_parts(table, yes_r, no_r, some_r, yes_l, no_l, some_l, choices):
    """(false prerequisite facts, false lock facts, false choice facts) of one memory in one world.
    choices: iterable of (step, attrs, mask)."""
    fr = len(set(yes_r) - table.req) + len(set(no_r) & table.req) + sum(not set(g) & table.req for g in some_r)
    fl = len(set(yes_l) - table.lock) + len(set(no_l) & table.lock) + sum(not set(g) & table.lock for g in some_l)
    fc = sum(not mask >> table.right[step, tuple(attrs)] & 1 for step, attrs, mask in choices)
    return fr, fl, fc


def mem_false(table, memory):
    """The same for a live learner memory (dict with relations, locking, contexts)."""
    r, l = memory["relations"], memory["locking"]
    ch = [(s, a, m) for c in memory["contexts"] for (s, a), m in c.own.items()]
    return false_parts(table, r.yes, r.no, r.some, l.yes, l.no, l.some, ch)


def scene_for(rules, label, seed, phase, index):
    from stage17 import tasks
    return tasks.training(rules, Random(f"xviii-train/{label}/{seed}/{phase}/{index}"))


def key_of(rules, scene):
    return frozenset(scene.targets[i] for i in closure(rules, scene.targets, scene.goals[0]))


def probe_scenes(rules, label, seed, seen):
    from stage17 import tasks
    out = []
    for index in range(20):
        s = tasks.short(rules, Random(f"xviii-probe/{label}/{seed}/{index}"), seen, index)
        if s is not None:
            out.append(s)
    return out


def play(rules, scene, log):
    """Logged actions through audit physics, no learner. (every outcome as logged, success)."""
    w = A.World(rules, scene.targets)
    right = True
    for t, c, adv in log:
        right &= int(w.step(t, c)[0]) == adv
    solved = any(w.d[g] == TOP for g in scene.goals)
    return right, int(solved and len(log) <= shortest(rules, scene.targets, scene.goals) + 2)


def state_hash(lr):
    """Everything a learner has stored, hashed (to see whether an examination changed anything)."""
    def rel(r):
        return (sorted(r.yes), sorted(r.no), sorted(map(sorted, r.some)))

    def mem(m):
        return (rel(m["relations"]), rel(m["locking"]),
                [sorted(c.own.items()) for c in m["contexts"]], m["current"], sorted(m["tests"].items(), key=repr),
                m["streak"], sorted((repr(k), list(v)) for k, v in m["record"].items()))
    blob = [mem(m) for m in lr.worlds] + [lr.home, lr.doubt, sorted(lr.rival.items()), len(lr.history), len(lr.events)]
    if lr.confirmed is not None:
        blob.append(mem(lr.confirmed))
    if lr.searching:
        s = lr.searching
        blob += [mem(s["scratch"]), mem(s["left"][1]), s["left"][0], list(s["cum"]), s["scratch_cum"], len(s["tasks"]),
                 [list(h) for h in s["held"]]]
    return hashlib.sha256(repr(blob).encode()).hexdigest()
