"""Replay archived Stage IV on private copies and verify its historical decision seal."""
import argparse
import json
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

from stage4 import history_verify, verify
from stage4.combined.__main__ import collect

PROJECT = Path(__file__).resolve().parent.parent
ARCHIVE = PROJECT / "stage4" / "results"


def replay():
    sealed = json.loads((ARCHIVE / "decision.json").read_text(encoding="utf8"))
    if collect(ARCHIVE / "official", ARCHIVE / "history-official") != sealed:
        raise ValueError("Stage IV historical fingerprint mismatch")
    receipts = {}
    with TemporaryDirectory(prefix="project-baby-stage4-") as tmp:
        for tag, folder, auditor in (("workbench", "official", verify),
                                    ("switchboard", "history-official", history_verify)):
            source = ARCHIVE / folder
            copy = Path(tmp) / folder
            copytree(source, copy)
            published = json.loads((source / "audit.json").read_text(encoding="utf8"))
            auditor.check(copy)
            actual = json.loads((copy / "audit.json").read_text(encoding="utf8"))
            if {k: v for k, v in actual.items() if k not in ("wall_s", "cpu_s")} != {
                k: v for k, v in published.items() if k not in ("wall_s", "cpu_s")
            }:
                keys = [k for k in actual if k not in ("cpu_s", "wall_s") and actual[k] != published.get(k)]
                raise ValueError(f"Historical independent replay differs for {tag} at {keys}")
            receipts[tag] = {"status": actual["status"], "counts": actual["counts"],
                             "seconds": actual["wall_s"]}
    return {"status": "passed", "baseline": "9572083", "workbench": sealed["workbench"],
            "historical_memory_bound": sealed["combined_active_memory_bound"], "replays": receipts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = replay()
    args.out.write_bytes((json.dumps(report, indent=2) + "\n").encode())
    print(report["status"])
