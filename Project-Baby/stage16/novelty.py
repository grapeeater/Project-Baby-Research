"""Mechanical check of fresh worlds. Prints no rule content.

py -3.12 -m stage16.novelty

For each fresh world and final seed it compares the set of prerequisite pairs with every set the
used families produce (their experiment seeds and many more). A world is `new` only if no seed of
it overlaps any used set, or an earlier fresh world, by REPEAT or more (shared / either).
Also runs the interface check and records each file's SHA-256.
"""
import hashlib
import importlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from stage11.env import check_family
from stage12 import study as xii
from stage16.study import FRESH, HERE, SEEDS, family, required_pairs

REPEAT = 0.9
USED_SEEDS = (list(range(1, 101)) + list(range(30001, 30013)) + list(range(60001, 60025))
              + list(range(70001, 70013)) + list(range(80001, 80025))
              + list(range(90001, 90013)) + list(range(92001, 92061))
              + list(range(94001, 94061)))


def used_families():
    names = ["alpha", "beta", "toddler", "oldsealed", "s1", "s2", "s3"]
    out = {n: (lambda seed, n=n: xii.family(n, seed)) for n in names}
    for stage, prefix in (("stage13", "f"), ("stage14", "g")):
        for i in range(1, 9):
            module = f"{stage}.sealed.{prefix}{i}"
            out[f"{prefix}{i}"] = lambda seed, m=module: importlib.import_module(m).Family(seed)
    return out


def used_sets():
    sets = {}
    for make in used_families().values():
        for seed in USED_SEEDS:
            truth = required_pairs(make(seed))
            sets[np.packbits(truth).tobytes()] = truth
    return np.stack(list(sets.values()))


def overlap(truth, others):
    shared = (others & truth).sum(1)
    either = (others | truth).sum(1)
    return float((shared / np.maximum(either, 1)).max())


def main():
    used = used_sets()
    report = dict(used_rule_sets=len(used), worlds={})
    earlier = []
    for name in FRESH:
        path = HERE / "sealed" / f"{name}.py"
        cls = importlib.import_module("stage16.sealed." + name).Family
        mine = np.stack([required_pairs(family(name, s)) for s in SEEDS])
        pool = used if not earlier else np.concatenate([used] + earlier)
        closest = max(overlap(truth, pool) for truth in mine)
        report["worlds"][name] = dict(
            new=closest < REPEAT, closest_overlap=round(closest, 2),
            problems=len(check_family(cls, SEEDS)),
            sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        earlier.append(mine)
    (HERE / "novelty.json").write_text(json.dumps(report, indent=1) + "\n", newline="\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
