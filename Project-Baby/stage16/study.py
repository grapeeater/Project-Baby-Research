"""Stage XVI on unfamiliar worlds. The rules are in PROTOCOL.md.

py -3.12 -m stage16.study final      after the learner and then the sealed worlds are committed
"""
import importlib
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path

import numpy as np

from stage12.learner import Relations, TUPLES, library
from stage13.learner import induce
from stage15 import measure as xv
from stage16.measure import ARMS, CONDITIONS, checks, run, summarize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FRESH = tuple(f"h{i}" for i in range(1, 9))
SEEDS = range(95001, 95025)
SAMPLED = 16
WORKERS = 8
MIN_WORLDS = 3                    # new reachable worlds needed for the check to mean anything
FROZEN = ("stage16", "stage15b", "stage15", "stage14", "stage13", "stage12", "stage11")


def family(name, seed):
    if name in FRESH:
        return importlib.import_module("stage16.sealed." + name).Family(seed)
    return xv.family(name, seed)


def required_pairs(rules):
    return np.array([t != u and bool(rules.requires(t, u)) for t in TUPLES for u in TUPLES])


def reachable(task):
    """Can the learner's explanations express the true prerequisite rule? (As Stage XIV.)"""
    name, seed = task
    truth = required_pairs(family(name, seed))
    yes = np.flatnonzero(truth)
    no = np.setdiff1d(np.flatnonzero(~truth), np.arange(64) * 65)
    literals = np.unpackbits(library()[0], axis=1).astype(bool)
    covering = literals[literals[:, yes].all(1)]
    wrong = covering[:, no]
    found = bool((~wrong.any(1)).any())
    if not found and len(wrong):
        matrix = wrong.astype(np.float32)
        found = bool(((matrix @ matrix.T) == 0).any())
    if not found:
        relations = Relations()
        relations.yes, relations.no = set(yes.tolist()), set(no.tolist())
        found = bool(relations.lookups())
    return task, found or bool(len(induce(yes, no)[0]))


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def main():
    dirty = git("status", "--porcelain", "--", *FROZEN, ":!stage16/dev", ":!stage15b/dev")
    if dirty:
        raise SystemExit("Commit before the final run:\n" + dirty)
    head = git("rev-parse", "HEAD")
    novelty = json.loads((HERE / "novelty.json").read_text())
    out = HERE / "results"
    out.mkdir()                                   # the final run happens once
    work = list(product(FRESH, CONDITIONS, SEEDS, ARMS))
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        reach = dict(pool.map(reachable, product(FRESH, SEEDS), chunksize=1))
        rows = list(pool.map(partial(run, rules_for=family), work, chunksize=1))
        picked = work[::max(1, len(work) // SAMPLED)][:SAMPLED]
        again = list(pool.map(partial(run, rules_for=family), picked, chunksize=1))
    key = lambda r: (r["family"], r["condition"], r["seed"], r["arm"])
    first = {key(r): r for r in rows}
    worlds = [n for n in FRESH if all(reach[n, s] for s in SEEDS)]
    counted = [n for n in worlds if novelty["worlds"][n]["new"]]
    summary = dict(commit=head, reachable=worlds, judged=counted,
                   reproduced=all(r == first[key(r)] for r in again))
    for arm in ARMS:
        mine = [r for r in rows if r["arm"] == arm]
        summary[arm] = summarize([r for r in mine if r["family"] in counted])
        summary[arm]["by_world"] = {n: summarize([r for r in mine if r["family"] == n])
                                    for n in FRESH}
    summary["checks"] = dict(A0_enough_new_worlds=len(counted) >= MIN_WORLDS,
                             **checks(summary["new"]))
    summary["false_knowledge_all_worlds"] = sum(r["false_rules"] + r["false_facts"] for r in rows)
    (out / "final-1.json").write_text(json.dumps(dict(summary=summary, rows=rows)))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    if sys.argv[1:] != ["final"]:
        raise SystemExit(__doc__)
    main()
