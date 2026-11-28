"""Post-freeze analysis of the old failures and behavioral novelty of the new split."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path

from stage4.combined.history_diagnosis import admissible_answers, survivors
from stage4.history_world import _board
from stage4.verify import digest
from .learner import Learner
from .world import HistoryWorld, PROTOCOL

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "stage4" / "results" / "history-official"


def historical_refit(candidate):
    """Replay the exact labels purchased by the old policy. This cannot test new acquisition."""
    audit = json.loads((OLD / "audit.json").read_text(encoding="utf8"))
    manifest = json.loads((OLD / "manifest.json").read_text(encoding="utf8"))
    totals = Counter()
    rows = []
    for seed in manifest["seeds"]:
        key = f"runs/{seed}-ternary-residual.json"
        if digest(OLD / key) != audit["programs_and_evaluations_sha256"][key]:
            raise ValueError("Changed historical trace")
        run = json.loads((OLD / key).read_text(encoding="utf8"))
        for index, trace in enumerate(run["boards"]):
            model = Learner(candidate)
            for q in trace["queries"]:
                model.observe(tuple(q["word"]), q["bit"])
            model.verify()
            admitted = survivors(model.obs)
            board = Counter()
            for row in run["predictions"]:
                if row["board"] != index:
                    continue
                w, actual = tuple(row["word"]), row["actual"]
                new = model.predict(w)
                previous = row["predicted"]
                board["predictions"] += 1
                board["new_errors"] += int(new != actual)
                if previous != actual:
                    category = "determined" if 0 in admissible_answers(admitted, w) else "ambiguous"
                    board[category + "_old_errors"] += 1
                    board[category + "_corrected"] += int(new == actual)
                elif new != actual:
                    board["previously_correct_lost"] += 1
            rows.append(dict(seed=seed, board=index, **board))
            totals.update(board)
    if totals["determined_old_errors"] != 42 or totals["ambiguous_old_errors"] != 109:
        raise ValueError("Incorrect historical panel")
    return {"candidate": candidate, "counts": dict(totals), "boards": rows}


def fingerprint(board):
    # Two inequivalent rooted Moore machines of <=3 states differ on a word
    # of length <=5 by partition refinement of their <=6-state disjoint union.
    # This behavioral check is independent of the generator's state-number encoding.
    return bytes(board.read(w) for n in range(6) for w in product(range(3), repeat=n))


def novelty():
    groups = {}
    for family in PROTOCOL["families"]:
        history = {fingerprint(_board(seed, family, i)[0])
                   for seed in PROTOCOL["prior_history_seeds"] + PROTOCOL["dev"] for i in range(3)}
        current = set()
        for seed in PROTOCOL["official"]:
            keys = {fingerprint(b) for b in HistoryWorld(seed, family).boards}
            if len(keys) != 3 or history & keys:
                raise ValueError("Behavioral law overlap")
            current.update(keys)
        groups[family] = {"historical_and_development_laws": len(history),
                          "final_board_instances": 3 * len(PROTOCOL["official"]),
                          "distinct_final_laws": len(current), "cross_split_overlap": 0}
    return groups


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((args.panel / "manifest.json").read_text(encoding="utf8"))
    audit = json.loads((args.panel / "audit.json").read_text(encoding="utf8"))
    if manifest["development"] or audit["status"] != "passed":
        raise ValueError("Run after completing a sealed formal evaluation")
    report = {"historical_refit": historical_refit(manifest["candidate"]), "novelty": novelty(),
              "formal_audit_sha256": digest(args.panel / "audit.json")}
    args.out.write_bytes((json.dumps(report, indent=2) + "\n").encode())
    print(json.dumps(report["historical_refit"]["counts"]))
