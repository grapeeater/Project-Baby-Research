"""Stage XVI, second attempt. The rules are in PROTOCOL.md.

py -3.12 -m stage16b.study final      after the worlds and eligibility.json are committed
"""
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path

from stage16.measure import ARMS, CONDITIONS, checks, run, summarize
from stage16b import eligibility
from stage16b.novelty import FRESH

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SEEDS = eligibility.SEEDS
SAMPLED = 16
WORKERS = 8
MIN_WORLDS = 3
FROZEN = ("stage16b", "stage16", "stage15b", "stage15", "stage14", "stage13", "stage12",
          "stage11")


def family(name, seed):
    return eligibility.load(name)(seed)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def summarize_all(rows, judged, worlds):
    out = {}
    for arm in ARMS:
        mine = [r for r in rows if r["arm"] == arm]
        out[arm] = summarize([r for r in mine if r["family"] in judged])
        out[arm]["by_world"] = {n: summarize([r for r in mine if r["family"] == n])
                                for n in worlds}
    return out


def main():
    dirty = git("status", "--porcelain", "--", *FROZEN, ":!stage16/dev", ":!stage15b/dev")
    if dirty:
        raise SystemExit("Commit before the final run:\n" + dirty)
    head = git("rev-parse", "HEAD")
    record = json.loads((HERE / "eligibility.json").read_text())["worlds"]
    worlds = [n for n in FRESH if n in record]
    judged = [n for n in worlds if record[n]["eligible"]]       # fixed before any run
    out = HERE / "results"
    out.mkdir()                                                 # the final run happens once
    work = list(product(worlds, CONDITIONS, SEEDS, ARMS))
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        rows = list(pool.map(partial(run, rules_for=family), work, chunksize=1))
        picked = work[::max(1, len(work) // SAMPLED)][:SAMPLED]
        again = list(pool.map(partial(run, rules_for=family), picked, chunksize=1))
    key = lambda r: (r["family"], r["condition"], r["seed"], r["arm"])
    first = {key(r): r for r in rows}
    summary = dict(commit=head, judged=judged,
                   reproduced=all(r == first[key(r)] for r in again),
                   **summarize_all(rows, judged, worlds))
    summary["checks"] = dict(A0_enough_new_worlds=len(judged) >= MIN_WORLDS,
                             **checks(summary["new"]))
    summary["false_knowledge_all_worlds"] = sum(r["false_rules"] + r["false_facts"] for r in rows)
    (out / "final-1.json").write_text(json.dumps(dict(summary=summary, rows=rows)))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    if sys.argv[1:] != ["final"]:
        raise SystemExit(__doc__)
    main()
