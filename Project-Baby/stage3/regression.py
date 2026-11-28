"""Rerun both earlier evidence verifiers in memory. Write only the Stage III receipt."""

import hashlib
import json
import time
from pathlib import Path
from unittest.mock import patch

import verify_evidence
from stage2 import verify as verify_two


ROOT = Path(__file__).resolve().parent.parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def equal(actual, expected, name):
    if json.loads(json.dumps(actual, allow_nan=False)) != expected:
        raise ValueError(f"{name} differs from the sealed evidence")


def run():
    start = time.monotonic()
    one, two = ROOT/"results"/"official", ROOT/"stage2"/"results"/"official"
    protected = ([one/k for k in ("manifest.json","summary.json","evidence_audit.json")] +
                 [two/k for k in ("manifest.json","summary.json","audit.json","effects.json","checkpoint_check.json")])
    hashes = {p.relative_to(ROOT).as_posix(): digest(p) for p in protected}
    manifest_details = {}
    for folder, stage, key in [(one,"stage1","files"),(two,"stage2","source_sha256")]:
        manifest = read(folder/"manifest.json")
        for filename, fingerprint in manifest[key].items():
            equal(digest(ROOT/filename), fingerprint, filename)
        manifest_details[stage] = {"frozen_files":len(manifest[key]),
            "source_revision":manifest.get("commit",manifest.get("source_commit"))}
    first = verify_evidence.verify(one)
    equal(first, read(one/"evidence_audit.json"), "Stage I evidence audit")
    captured = {}

    def capture(path, obj):
        if path.parent != two or path.name not in ("audit.json","effects.json","checkpoint_check.json"):
            raise ValueError(f"Unexpected verifier output path {path}")
        captured[path.name] = obj

    with patch.object(verify_two, "save", capture):
        verify_two.check(two)
    equal(sorted(captured), ["audit.json","checkpoint_check.json","effects.json"], "Stage II regenerated inventory")
    for name, regenerated in captured.items():
        original = read(two/name)
        if name == "audit.json":
            regenerated = dict(regenerated)
            regenerated.pop("wall_s")
            original.pop("wall_s")
        equal(regenerated, original, f"Stage II {name}")
    equal({p.relative_to(ROOT).as_posix(): digest(p) for p in protected}, hashes, "Sealed evidence file digests")
    second = captured["audit.json"]
    return {"status":"passed","manifests":manifest_details,"sealed_sha256":hashes,
            "stage1":dict(workers=first["verified_workers"], **first["trace_reconciliation"]),
            "stage2":dict(**second["independently_reconciled"], matched_effects=len(captured["effects.json"]["samples"]),
                          checkpoints=captured["checkpoint_check.json"]),
            "verified_outputs":["Stage I audit", "Stage II audit excluding elapsed seconds", "Stage II effects",
                                "Stage II checkpoint restoration"],
            "wall_s":time.monotonic()-start}


if __name__ == "__main__":
    result = ROOT/"stage3"/"regression.json"
    try:
        receipt = run()
    except Exception as error:
        receipt = {"status":"failed", "reason":f"{type(error).__name__}: {error}"}
    temporary = result.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(receipt, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    temporary.replace(result)
    print(receipt["status"], receipt.get("reason",""), flush=True)
    raise SystemExit(int(receipt["status"] != "passed"))
