"""Apply the frozen advancement rules and historical checks to the formal evidence."""
import argparse
import json
from pathlib import Path

from stage4.verify import digest
from .preservation import ARCHIVE


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def decide(panel, receipts):
    audit = read(panel / "audit.json")
    measured = read(panel / "summary.json")
    manifest = read(panel / "manifest.json")
    if audit["status"] != "passed" or audit["development"] or manifest["development"]:
        raise ValueError("A passed independent audit from formal boards is required")
    if manifest["candidate"] != manifest["protocol"]["official_candidate"]:
        raise ValueError("Official candidate differed from the selection")
    if digest(panel / "manifest.json") != audit["manifest_sha256"] or digest(panel / "summary.json") != audit["summary_sha256"]:
        raise ValueError("Formal manifest or summary changed")
    for name, checksum in audit["programs_and_evaluations_sha256"].items():
        if digest(panel / name) != checksum:
            raise ValueError("Changed measured evidence " + name)
    original = read(ARCHIVE / "decision.json")
    historical = read(receipts / "stage4_replay.json")
    prior = read(receipts / "prior_regression.json")
    checks = read(receipts / "diagnosis.json")
    if checks["formal_audit_sha256"] != digest(panel / "audit.json"):
        raise ValueError("Diagnosis belongs to a different formal audit")
    if prior["status"] != "passed" or historical["status"] != "passed" or historical["workbench"] != original["workbench"]:
        raise ValueError("Prior developmental evidence unavailable or changed")
    candidate = manifest["candidate"]
    families = manifest["protocol"]["families"]
    old_peak = original["combined_active_memory_bound"]
    new_peak = max(measured["groups"][f][candidate]["max_bytes"] for f in families)
    performance = audit["independent_gates"]
    if performance != measured["gates"] or measured["performance_pass"] != all(performance.values()):
        raise ValueError("Official and independent promotion gates differ")
    requirements = {
        "retained_workbench_capabilities": all(v for k, v in historical["workbench"].items() if k != "material_advantage"),
        **performance,
        "paid_evidence_consistent": all(audit["diagnosis"][f + "/" + candidate]["evidence_rule_conflicts"] == 0 for f in families),
        "formal_laws_unseen_during_development": all(checks["novelty"][f]["cross_split_overlap"] == 0 for f in families),
        "retained_memory_within_ceiling": old_peak + new_peak <= manifest["protocol"]["memory_bytes"],
    }
    return {"advance": all(requirements.values()), "stage": "infant" if all(requirements.values()) else "newborn",
            "frozen_revision": manifest["commit"], "candidate": candidate, "requirements": requirements,
            "old_component_peak_sum": old_peak, "new_three_model_peak": new_peak,
            "combined_memory_bound": old_peak + new_peak, "memory_ceiling": manifest["protocol"]["memory_bytes"],
            "sha256": {name: digest(receipts / name) for name in (
                "prior_regression.json", "stage4_replay.json", "historical_blockers.json", "diagnosis.json")},
            "formal_audit_sha256": digest(panel / "audit.json")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("--receipts", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = decide(args.panel, args.receipts)
    args.out.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(result["stage"])
