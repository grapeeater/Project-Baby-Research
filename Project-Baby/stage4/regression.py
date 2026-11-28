"""Verify frozen Stages I–III before evaluating Stage IV. Earlier archives are read only."""
import hashlib
import json
from pathlib import Path
import subprocess
import time
from unittest.mock import patch

from stage3 import check_effects, regression, verify


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
BASE = "067d400905d58c497a29ad355d16f6b136661429"


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked_seal(folder):
    seal_file = folder/"seal.json"
    prefix = subprocess.check_output(["git","rev-parse","--show-prefix"],cwd=PROJECT,text=True).strip()
    archived = subprocess.check_output(["git","show",f"{BASE}:{prefix}stage3/results/official/seal.json"],cwd=PROJECT)
    if archived != seal_file.read_bytes():
        raise ValueError("Stage III seal differs from the baseline revision")
    seal = json.loads(archived)
    if seal["status"] != "verified":
        raise ValueError("Stage III seal did not pass")
    files = {p.relative_to(folder).as_posix():checksum(p) for p in folder.rglob("*")
             if p.is_file() and p != seal_file}
    if files != seal["artifacts"]:
        raise ValueError("Stage III evidence differs from its sealed inventory")
    return checksum(seal_file), len(files)


def replay_without_writes(module, folder, filename):
    old = json.loads((folder/filename).read_text(encoding="utf8"))
    with patch.object(module, "save") as capture:
        result = module.check(folder)
    capture.assert_called_once_with(folder/filename, result)
    new = json.loads(json.dumps(result))
    for key in ("wall_s", "cpu_s"):
        new.pop(key)
        old.pop(key)
    if new != old:
        raise ValueError(f"Stage III independent replay differed in {filename}")
    return result


def run():
    wall = time.monotonic()
    folder = PROJECT/"stage3"/"results"/"official"
    sealed = checked_seal(folder)
    prior = regression.run()
    first = prior["stage1"]
    second = prior["stage2"]
    effects = replay_without_writes(check_effects, folder, "effects_check.json")
    third = replay_without_writes(verify, folder, "audit.json")
    if checked_seal(folder) != sealed:
        raise ValueError("Stage III archive changed during replay")
    return dict(status="passed",baseline=BASE,stage1=first,stage2=second,
                stage3=dict(workers=third["verified_workers"],**third["totals"],
                            effects=effects["effects"], checked_horizons=effects["fully_revalued_horizons"],
                            elapsed_replay_s=third["wall_s"]),
                stage3_seal=sealed[0],stage3_archived_files=sealed[1],
                prior_sealed_sha256=prior["sealed_sha256"],elapsed_s=time.monotonic()-wall)


if __name__ == "__main__":
    receipt = run()
    output = HERE/"prior_regression.json"
    temp = output.with_suffix(".json.tmp")
    temp.write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
    temp.replace(output)
    print(json.dumps(receipt,indent=2))
