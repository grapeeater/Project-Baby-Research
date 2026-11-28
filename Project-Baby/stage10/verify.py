"""Check saved Stage X results with separate physics. py -3.12 -m stage10.verify

1. Replays every logged action with its own rules (no use of env.Episode).
2. Recomputes every task's shortest solution by breadth-first search.
3. Restores each stable-condition checkpoint and reruns its frozen probes.
4. Reruns every lifetime from its seed and compares the logs.
"""
import gzip
import json
import pickle
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from stage10.env import World
from stage10.study import probe, run_lifetime

RESULTS = Path(__file__).resolve().parent / "results"


def physics(family, row):
    """An independent transition function over (dials, held)."""
    targets, items, law = row["targets"], row["items"], row["law"]
    g = law["gate_axis"]

    def step(state, action):
        dials, held = state
        if action[0] == "take":
            assert family == "yard"
            return (dials, items[action[1]]), False
        if action[0] == "press":
            assert family == "bench"
            target, choice = action[1], action[2]
        else:
            assert family == "yard" and action[0] == "use" and held is not None
            target, choice = action[1], held
        level = dials[target]
        need = law["gate"][targets[target][g]]
        open_ = need is None or all(
            dials[i] == 2 for i, m in enumerate(targets) if i != target and m[g] == need)
        right = level < 2 and law["choice"][level][targets[target][law["axis"][level]]] == choice
        if not (open_ and right):
            return state, False
        new = dials[:target] + (level + 1,) + dials[target + 1:]
        return (new, None if action[0] == "use" else held), True

    return step


def shortest(family, row):
    step = physics(family, row)
    n = len(row["targets"])
    if family == "bench":
        actions = [("press", t, c) for t in range(n) for c in range(4)]
    else:
        actions = [("take", i) for i in range(4)] + [("use", t) for t in range(n)]
    frontier = [((0,) * n, None)]
    seen = set(frontier)
    for depth in range(60):
        if any(all(s[0][goal] == 2 for goal in row["goals"]) for s in frontier):
            return depth
        following = []
        for state in frontier:
            for action in actions:
                if action[0] == "use" and state[1] is None:
                    continue
                new, _ = step(state, action)
                if new not in seen:
                    seen.add(new)
                    following.append(new)
        frontier = following
    raise AssertionError("Goal unreachable")


def check_row(family, row):
    step = physics(family, row)
    state = ((0,) * len(row["targets"]), None)
    solved = False
    for action in row["log"]:
        assert not solved, "Action after the goal"
        state, advanced = step(state, action[:-1])
        assert advanced == bool(action[-1]), "Outcome differs"
        solved = all(state[0][goal] == 2 for goal in row["goals"])
    best = shortest(family, row)
    assert best == row["shortest"], "Shortest solution differs"
    assert solved == row["solved"]
    assert row["success"] == (solved and len(row["log"]) <= best + 2)
    return len(row["log"])


def normal(value):
    return json.loads(json.dumps(value))


def check_file(path):
    with gzip.open(path, "rt") as handle:
        data = json.load(handle)
    family, condition, lifetime, arm = (data[k] for k in
                                        ("family", "condition", "lifetime", "arm"))
    world = World(family, lifetime)
    actions = restored = 0
    for row in data["episodes"] + data["probes"]:
        if "kind" in row:
            scene = world.scene(row["kind"], row["index"])
            law = world.a if row["when"] in ("before", "end") else world.b
        else:
            scene, law = world.scene("train", row["index"]), world.law(condition, row["index"])
        assert normal(scene.targets) == row["targets"] and list(scene.goals) == row["goals"]
        assert normal(law.choice) == row["law"]["choice"]
        actions += check_row(family, row)
    checkpoint = RESULTS / "checkpoints" / (path.name[:-8] + ".pkl")
    if arm == "baby" and condition == "stable":
        learner = pickle.loads(checkpoint.read_bytes())
        for kind in ("combo", "layout"):
            again = probe(learner, world, kind, world.a)
            saved = [r for r in data["probes"] if r["kind"] == kind]
            assert [normal(r["log"]) for r in again] == [r["log"] for r in saved]
            restored += len(again)
    _, rerun = run_lifetime((family, condition, lifetime, arm))
    for key in ("episodes", "probes"):
        assert [normal(r["log"]) for r in rerun[key]] == [r["log"] for r in data[key]]
    return actions, len(data["episodes"]) + len(data["probes"]), restored


def main():
    files = sorted(RESULTS.glob("*.json.gz"))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(check_file, files, chunksize=4))
    report = dict(files=len(files), actions_replayed=sum(r[0] for r in rows),
                  tasks_checked=sum(r[1] for r in rows),
                  checkpoint_probes_reproduced=sum(r[2] for r in rows),
                  lifetimes_rerun=len(files), passed=len(files) == 576)
    (RESULTS / "verify.json").write_text(json.dumps(report, indent=1) + "\n")
    print(report)


if __name__ == "__main__":
    main()
