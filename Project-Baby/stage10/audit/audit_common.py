"""Auditor's own loader, physics and statistics. Does not import stage10.study or stage10.verify.

Physics is written from the words of PROTOCOL.md, not from env.py or verify.py.
"""
import gzip
import json
from pathlib import Path

import numpy as np

RESULTS = Path(__file__).resolve().parent.parent / "results"
FAMILIES = ("bench", "yard")
CONDITIONS = ("stable", "sudden", "gradual", "return")
ARMS = ("baby", "conventional", "blank")
FINAL = tuple(range(20001, 20025))


def load_all():
    out = {}
    for path in sorted(RESULTS.glob("*.json.gz")):
        with gzip.open(path, "rt") as handle:
            data = json.load(handle)
        key = (data["family"], data["condition"], data["lifetime"], data["arm"])
        assert path.name == "%s-%s-%d-%s.json.gz" % key, path.name
        assert key not in out
        out[key] = data
    return out


# ---- physics from the protocol text -------------------------------------------------
def prerequisites_done(row, dials, target):
    law = row["law"]
    g = law["gate_axis"]
    need = law["gate"][row["targets"][target][g]]
    if need is None:
        return True
    for j, marking in enumerate(row["targets"]):
        if j != target and marking[g] == need and dials[j] != 2:
            return False
    return True


def right_choice(law, level, marking):
    return law["choice"][level][marking[law["axis"][level]]]


def apply(family, row, dials, held, action):
    """Returns (dials, held, advanced). `action` has no outcome flag."""
    verb = action[0]
    if family == "bench":
        if verb != "press":
            raise ValueError("bench has only press")
        target, choice = action[1], action[2]
    else:
        if verb == "take":
            return dials, row["items"][action[1]], False
        if verb != "use" or held is None:
            raise ValueError("yard: use needs a held item")
        target, choice = action[1], held
    level = dials[target]
    if level >= 2 or not prerequisites_done(row, dials, target):
        return dials, held, False
    if right_choice(row["law"], level, row["targets"][target]) != choice:
        return dials, held, False
    new = list(dials)
    new[target] += 1
    return tuple(new), (None if family == "yard" else held), True


def replay(family, row):
    """Replays a logged episode. Returns dict(agree, solved_at, actions_after_goal)."""
    dials, held = (0,) * len(row["targets"]), None
    agree, solved_at, after = True, None, 0
    for n, entry in enumerate(row["log"]):
        if solved_at is not None:
            after += 1
        *action, flag = entry
        dials, held, advanced = apply(family, row, dials, held, action)
        if bool(flag) != advanced:
            agree = False
        if solved_at is None and all(dials[g] == 2 for g in row["goals"]):
            solved_at = n + 1
    return dict(agree=agree, solved_at=solved_at, after=after)


def bfs_shortest(family, row):
    n = len(row["targets"])
    if family == "bench":
        actions = [("press", t, c) for t in range(n) for c in range(4)]
    else:
        actions = [("take", i) for i in range(len(row["items"]))] + [("use", t) for t in range(n)]
    start = ((0,) * n, None)
    frontier, seen, depth = [start], {start}, 0
    while frontier:
        if any(all(d[g] == 2 for g in row["goals"]) for d, _ in frontier):
            return depth
        nxt = []
        for dials, held in frontier:
            for action in actions:
                if action[0] == "use" and held is None:
                    continue
                d2, h2, _ = apply(family, row, dials, held, action)
                if (d2, h2) not in seen:
                    seen.add((d2, h2))
                    nxt.append((d2, h2))
        frontier, depth = nxt, depth + 1
    return None


def my_success(family, row, cache={}):
    """Success by the protocol's words: solved within shortest solution + 2 actions."""
    key = (family, json.dumps([row["targets"], row["goals"], row["items"], row["law"]]))
    if key not in cache:
        cache[key] = bfs_shortest(family, row)
    best = cache[key]
    r = replay(family, row)
    ok = r["solved_at"] is not None and r["solved_at"] <= best + 2
    return ok, best, r


def interval(per_lifetime, draws=10_000, seed=80_000):
    values = np.asarray(per_lifetime, dtype=float)
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(values), size=(draws, len(values)))
    means = values[picks].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return float(values.mean()), float(low), float(high)


def law_diff(a, b):
    """(step, axis deciding that step, set of marking values whose right choice differs)."""
    assert a["axis"] == b["axis"] and a["gate_axis"] == b["gate_axis"] and a["gate"] == b["gate"]
    steps = [s for s in range(2) if a["choice"][s] != b["choice"][s]]
    assert len(steps) == 1, steps
    s = steps[0]
    values = {v for v in range(4) if a["choice"][s][v] != b["choice"][s][v]}
    return s, a["axis"][s], values


def needed_targets(row):
    """Goal targets plus everything they transitively depend on, from the recorded law."""
    g = row["law"]["gate_axis"]
    need = set(row["goals"])
    grew = True
    while grew:
        grew = False
        for t in list(need):
            want = row["law"]["gate"][row["targets"][t][g]]
            if want is None:
                continue
            for j, m in enumerate(row["targets"]):
                if j != t and m[g] == want and j not in need:
                    need.add(j)
                    grew = True
    return need
