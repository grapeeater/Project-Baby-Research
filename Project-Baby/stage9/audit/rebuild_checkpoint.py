"""Reconstruct a lifetime checkpoint and compare every outcome with archived evidence."""
import hashlib
import json
import pickle
from pathlib import Path

from stage4.history_world import _board
from stage8.study import families, run_board
from stage9.learner import Lifetime

ROOT = Path(__file__).resolve().parent.parent
SEED = 9102
KIND = "shift"


def main():
    selection = json.loads((ROOT / "selection.json").read_text())
    with (ROOT / "results" / f"{KIND}-{SEED}-baby.jsonl").open() as stream:
        rows = [json.loads(line) for line in stream]
    if len(rows) != 600:
        raise ValueError("Expected 600 recorded boards")
    learner = Lifetime(selection["mechanism"], selection["hazard"], selection["threshold"])
    for k, family in enumerate(families(KIND, SEED)):
        row = rows[k]
        board, _ = _board(SEED * 1000 + k, family, 0)
        if row["seed"] != SEED * 1000 + k or row["family"] != family:
            raise ValueError(f"Recorded world mismatch at board {k}")
        physics = json.loads(json.dumps([board.start, board.transitions, board.lights]))
        if row["board"] != physics or row["prior"] != learner.prior.probs().tolist():
            raise ValueError(f"Recorded state mismatch at board {k}")
        if row["worlds"] != len(learner.prior.worlds):
            raise ValueError(f"Recorded memory mismatch at board {k}")
        model = learner.new_board()
        cost, wrong, survivors = run_board(model, board)
        if (cost, wrong, survivors) != (row["cost"], row["wrong_words"], row["survivors"]):
            raise ValueError(f"Recorded outcome mismatch at board {k}")
        learner.finish(model)
        if (k + 1) % 100 == 0:
            print(f"Replayed {k + 1}/600 boards", flush=True)
    recorded = json.loads((ROOT / "results" / "summary.json").read_text())
    if [list(x) for x in learner.prior.worlds] != recorded["remembered_worlds"][f"{KIND}/{SEED}"]:
        raise ValueError("Final remembered worlds differ")
    payload = pickle.dumps(learner, protocol=5)
    restored = pickle.loads(payload)
    if restored.prior.probs().tolist() != learner.prior.probs().tolist():
        raise ValueError("Restoration changed learned prior")
    if restored.prior.worlds != learner.prior.worlds:
        raise ValueError("Restoration changed remembered worlds")
    target = ROOT / "checkpoints"
    target.mkdir(exist_ok=True)
    (target / "shift-9102-replayed.pkl").write_bytes(payload)
    metadata = dict(source_commit="3291d94", source_lifetime=SEED, lifetime_type=KIND,
                    boards_replayed=600, reconstruction="fresh deterministic replay of recorded lifetime",
                    historical_failures=sum(row["failed"] for row in rows),
                    learned_prior=learner.prior.probs().tolist(),
                    remembered_worlds=[list(x) for x in learner.prior.worlds],
                    pickle_bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest(),
                    restoration_check="passed")
    (target / "shift-9102-replayed.json").write_bytes((json.dumps(metadata,indent=2)+"\n").encode())
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
