"""Audit helpers for Stage XVIII-b and XVIII-c. Physics, truth tables and the transfer and twin
worlds are the audit's own (stage17/audit/audit_common.py, stage18/audit/a18_common.py); only the
learner, the task generators and the sealed worlds are imported from the stages."""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "stage17" / "audit"))
sys.path.insert(0, str(ROOT / "stage18" / "audit"))
sys.path.insert(0, str(HERE))
import a18_common as C  # noqa: E402
from a18_common import D, Table, drive, key_of, play, probe_scenes, scene_for  # noqa: E402,F401

SETS = [["q1", "q3", "q5", "q7"], ["q3", "q5", "q7", "q8"], ["q5", "q7", "q8", "q9"], ["q7", "q8", "q9", "q10"],
        ["q8", "q9", "q10", "q11"], ["q9", "q10", "q11", "q12"], ["q10", "q11", "q12", "q1"], ["q11", "q12", "q1", "q3"],
        ["q12", "q1", "q3", "q5"]]


class Twin:
    """A's choices with B's prerequisites and locks (written here, not imported)."""
    def __init__(self, a, b):
        self.right, self.requires, self.locks = a.right, b.requires, b.locks


def fam(name, seed):
    return importlib.import_module("stage18b.sealed." + name).Family(seed)


def four(key, seed):
    """(A, B, C, D), labels, (A, B, C, twin), twin labels for a fresh set."""
    made = [fam(n, seed) for n in key]
    worlds = made[:3] + [D(made[0], made[3])]
    labels = list(key[:3]) + [f"{key[0]}+{key[3]}"]
    twins = made[:3] + [Twin(made[0], made[1])]
    return worlds, labels, twins, list(key[:3]) + [f"{key[0]}|{key[1]}"]


def fact_false(table, fact):
    """Is one recorded fact false in a world? Facts as stage18b/facts.py writes them."""
    kind = fact[0]
    if kind == "c":
        return not fact[6] >> table.right[fact[2], tuple(fact[3:6])] & 1
    real = table.req if kind[0] == "r" else table.lock
    if kind[1] == "y":
        return fact[1] not in real
    if kind[1] == "n":
        return fact[1] in real
    return not any(p in real for p in fact[1:])


def walk(changes):
    """{memory: set of facts} after each task, from the recorded changes (the audit's own reading)."""
    now = {}
    for change in changes:
        for name, added, removed in change:
            if added is None:
                now.pop(name)
                continue
            facts = now.setdefault(name, set())
            for f in removed:
                facts.discard(tuple(f))
            for f in added:
                facts.add(tuple(f))
        yield now


def schedule(kind):
    if kind in ("cycle6", "cycle12"):
        n = int(kind[5:])
        return [(w, n, False) for _ in range(96 // n) for w in (0, 1, 2)]
    if kind == "protect":
        fast = [(w, n, False) for n, rounds in ((6, 4), (12, 2), (3, 4)) for _ in range(rounds) for w in (0, 1, 2)]
        fast[-1] = (fast[-1][0], fast[-1][1], True)
        return [(0, 120, False), (1, 120, False), (2, 120, True)] + fast
    return [(0, 90, True), (3, 60, False), (0, 60, True), (3, 60, False), (0, 30, True)]
