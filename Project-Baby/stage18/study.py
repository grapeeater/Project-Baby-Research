"""Stage XVIII registered run. The rules are in PROTOCOL.md.

py -3.12 -m stage18.study final       once, after the worlds and eligibility.json are committed
py -3.12 -m stage18.study replay      checks the saved record against its action logs
"""
import gzip
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from stage18 import eligibility, measure
from stage18.run import Transfer, lifetime, scene_for
from stage17.world import Episode, shortest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORKERS = 8
SAMPLED = 12
ARMS = ("new", "previous", "wiped")
FROZEN = ("stage18", "stage17", "stage16b", "stage16", "stage15b", "stage15", "stage14",
          "stage13", "stage12", "stage11", "accounting.py")


def worlds_for(names, seed, loader=None):
    loader = loader or eligibility.load
    made = [loader(n)(seed) for n in names]
    return made[:3] + [Transfer(made[0], made[3])]


def run(task):
    names, seed, arm = task
    labels = list(names[:3]) + [f"{names[0]}+{names[3]}"]
    out = lifetime(worlds_for(names, seed), labels, seed, arm, curves=arm != "previous")
    from accounting import resident_bytes
    from stage12.learner import library_bytes
    from stage13.learner import term_bytes
    from stage18.forms import atom_bytes
    out["bytes"] = int(resident_bytes(out.pop("learner")) + library_bytes() + term_bytes()
                       + atom_bytes())
    return out


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def main():
    dirty = git("status", "--porcelain", "--", *FROZEN, ":!stage18/dev", ":!stage17/dev",
                ":!stage17/audit", ":!stage16/dev", ":!stage15b/dev")
    if dirty:
        raise SystemExit("Commit before the final run:\n" + dirty)
    head = git("rev-parse", "HEAD")
    record = json.loads((HERE / "eligibility.json").read_text())
    sets = [tuple(s) for s in record["sets"]]                   # fixed before any run
    out = HERE / "results"
    out.mkdir()                                                 # the final run happens once
    work = list(product(sets, eligibility.SEEDS, ARMS))
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        rows = list(pool.map(run, work, chunksize=1))
        picked = list(range(0, len(work), max(1, len(work) // SAMPLED)))[:SAMPLED]
        again = list(pool.map(run, [work[i] for i in picked], chunksize=1))
    same = lambda a, b: dict(a, bytes=0) == dict(b, bytes=0)
    reproduced = all(same(rows[i], b) for i, b in zip(picked, again))
    summary = dict(commit=head, sets=sets, reproduced=reproduced, **measure.summarize(rows))
    summary["checks"] = dict(P0_enough_new_sets=len(sets) >= eligibility.MIN_SETS,
                             **measure.checks(summary), P8_reproduced=reproduced)
    with gzip.open(out / "final-1.json.gz", "wt") as handle:
        json.dump(dict(summary=summary, rows=rows), handle)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


def replay():
    """Run every logged learning action through the world again, without any learner."""
    with gzip.open(HERE / "results" / "final-1.json.gz", "rt") as handle:
        rows = json.load(handle)["rows"]
    checked = wrong = 0
    for row in rows:
        worlds = worlds_for(tuple(row["sets"]), row["seed"])
        labels = list(row["sets"][:3]) + [f"{row['sets'][0]}+{row['sets'][3]}"]
        for visit, entry in enumerate(row["visits"]):
            rules, name = worlds[entry["world"]], labels[entry["world"]]
            for index, log in enumerate(entry["logs"]):
                scene = scene_for(rules, name, row["seed"], visit, index)
                episode = Episode(rules, scene)
                right = True
                for target, choice, advanced in log:
                    right &= int(episode.step((target, choice))[0]) == advanced
                success = int(episode.solved() and len(log) <= shortest(rules, scene) + 2)
                wrong += not (right and success == entry["success"][index])
                checked += 1
    print(f"replayed {checked} tasks, {wrong} disagree")


if __name__ == "__main__":
    if sys.argv[1:] == ["final"]:
        main()
    elif sys.argv[1:] == ["replay"]:
        replay()
    else:
        raise SystemExit(__doc__)
