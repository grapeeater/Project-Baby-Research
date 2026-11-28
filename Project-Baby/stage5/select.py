"""Select the final candidate exclusively from the two registered development panels."""
import argparse
import json
from pathlib import Path


def select(paths):
    ranks = {}
    for path in paths:
        manifest = json.loads((path / "manifest.json").read_text(encoding="utf8"))
        audit = json.loads((path / "audit.json").read_text(encoding="utf8"))
        summary = json.loads((path / "summary.json").read_text(encoding="utf8"))
        if not manifest["development"] or audit["status"] != "passed":
            raise ValueError("Candidate selection requires independently replayed practice data")
        candidate = manifest["candidate"]
        families = manifest["protocol"]["families"]
        if any(audit["diagnosis"][f + "/" + candidate]["evidence_rule_conflicts"] for f in families):
            raise ValueError("Cannot deploy a rule contradicting measured observations")
        contrasts = [summary["comparisons"][f]["strongest"] for f in families]
        ranks[candidate] = [
            all(summary["gates"].values()),
            min(row[k]["interval"][0] for k in ("accuracy", "joint") for row in contrasts),
            min(row["cost_saving"]["interval"][0] for row in contrasts),
        ]
    if set(ranks) != {"consistent", "adaptive"}:
        raise ValueError("Expected both practice candidates")
    return {"official_candidate": max(ranks, key=ranks.get), "development_rank": ranks,
            "order": ["passed all existing gates", "worst paired accuracy or joint-goal lower bound",
                      "worst paired saving lower bound"], "formal_worlds_opened": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("alternative", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = select((args.first, args.alternative))
    args.out.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(result["official_candidate"])
