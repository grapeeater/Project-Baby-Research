"""Eligibility of the fresh worlds, decided before the learner meets any of them.

py -3.12 -m stage16b.novelty check k1 k2     what an author may run: pass or fail only
py -3.12 -m stage16b.novelty record          all fresh worlds; writes eligibility.json

A world is new if no seed of it shares REPEAT or more (shared / either) of its prerequisite pairs
with any rule set a used family produces (and, in `record`, with an earlier fresh world). It is
eligible if it is new, passes the interface check and every rule is expressible (eligibility.py).
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from stage16 import novelty as first
from stage16.study import family as first_family
from stage16b import eligibility

HERE = Path(__file__).resolve().parent
FRESH = tuple(f"k{i}" for i in range(1, 9))
REPEAT = first.REPEAT                       # unchanged from the first attempt
USED_SEEDS = first.USED_SEEDS + list(range(95001, 95025)) + list(eligibility.SEEDS)
CACHE = HERE / "used_rules.npy"


def used_sets():
    if CACHE.exists():
        return np.unpackbits(np.load(CACHE), axis=1).astype(bool)
    families = first.used_families()
    for i in range(1, 9):                   # the first attempt's worlds are now used
        families[f"h{i}"] = lambda seed, n=f"h{i}": first_family(n, seed)
    sets = {}
    for make in families.values():
        for seed in USED_SEEDS:
            truth = eligibility.required_pairs(make(seed))
            sets[np.packbits(truth).tobytes()] = truth
    stacked = np.stack(list(sets.values()))
    np.save(CACHE, np.packbits(stacked, axis=1))
    return stacked


def sets_of(name):
    cls = eligibility.load(name)
    return np.stack([eligibility.required_pairs(cls(s)) for s in eligibility.SEEDS])


def examine(name, pool):
    result = eligibility.check(name)
    mine = sets_of(name)
    closest = max(first.overlap(truth, pool) for truth in mine)
    result.update(new=closest < REPEAT, closest_overlap=round(closest, 2))
    result["eligible"] = bool(result["new"] and result["prerequisite"] and result["choices"]
                              and not result["interface"])
    return result, mine


def main(argv):
    used = used_sets()
    if argv[:1] == ["check"]:
        for name in argv[1:]:
            result, _ = examine(name, used)
            result.pop("closest_overlap")
            print(name, result)
        return
    if argv != ["record"]:
        raise SystemExit(__doc__)
    report, pool = dict(used_rule_sets=len(used), worlds={}), used
    for name in FRESH:
        if not (HERE / "sealed" / f"{name}.py").exists():
            continue
        result, mine = examine(name, pool)
        result["interface"] = len(result["interface"])
        result.pop("bad_choice_cases")
        result["sha256"] = hashlib.sha256((HERE / "sealed" / f"{name}.py").read_bytes()).hexdigest()
        report["worlds"][name] = result
        pool = np.concatenate([pool, mine])
    (HERE / "eligibility.json").write_text(json.dumps(report, indent=1) + "\n", newline="\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
