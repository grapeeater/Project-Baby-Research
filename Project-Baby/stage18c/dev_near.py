"""Stage XVIII-c development: the auditor's look-alike world test (D agrees with A on a chosen share
of situations), run for the learners side by side. Used worlds (q1-q12) and the auditor's physics.
`stage18c/audit/c_tests.py` is not modified: this imports its `Near` world and `run_near` and only
changes which learners are compared.

py -3.12 -m stage18c.dev_near <seeds> <workers> [arms] [shares] [set-index]
    arms: b,c,branch,switch plus controlled routing arms; shares: e.g. 0.45,0.6,0.75
    set-index restricts the world set for small development runs; omitted means all sets.
Each finished run is appended to dev/near-<arms>.jsonl as it finishes, so a stopped run resumes.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "audit"))
sys.path.insert(0, str(HERE.parent))
import c_tests  # noqa: E402
from b_common import SETS  # noqa: E402


def make(arm):
    if arm == "branch":
        from stage18c.learner_branch import Branching
        return Branching("baby")
    if arm == "switch":
        from stage18c.learner_switch import Switching
        return Switching("baby")
    if arm in ("b", "c"):
        return c_tests.make_original(arm)
    from stage18c.dev_route import make as route_make
    return route_make(arm)


c_tests.make_original = c_tests.make
c_tests.make = make


def mean(v):
    v = list(v)
    return sum(v) / len(v) if v else float("nan")


def one(task):
    return c_tests.run_near(task)


def main(argv):
    n, workers = int(argv[0]), int(argv[1])
    arms = tuple(argv[2].split(",")) if len(argv) > 2 else ("b", "branch", "switch")
    shares = tuple(float(x) for x in argv[3].split(",")) if len(argv) > 3 else (0.45, 0.6, 0.75)
    seeds = range(990101, 990101 + n)
    part = HERE / "dev" / f"near-{'-'.join(arms)}.jsonl"
    outs = [json.loads(x) for x in open(part)] if part.exists() else []
    have = {json.dumps([o["key"], o["seed"], o["share"], o["arm"]]) for o in outs}
    keys = SETS if len(argv) <= 4 else [SETS[int(argv[4])]]
    work = [(key, seed, share, arm) for key in keys for seed in seeds for share in shares for arm in arms]
    todo = [t for t in work if json.dumps([t[0], t[1], t[2], t[3]]) not in have]
    with ProcessPoolExecutor(max_workers=workers) as pool, open(part, "a") as keep:
        for o in pool.map(one, todo, chunksize=1):
            outs.append(o)
            keep.write(json.dumps(o) + chr(10))
            keep.flush()
    text = ""
    for share in shares:
        for arm in arms:
            m = [o for o in outs if o["share"] == share and o["arm"] == arm]
            if not m:
                continue
            text += (f"share {share} (actual {mean(o['agree'] for o in m):.2f}) {arm:6s}: n {len(m)}"
                     f" | lifetimes with a false established fact {sum(o['most'] > 0 for o in m)}"
                     f" (most {max(o['most'] for o in m)})"
                     f" | D success {mean(o['d_success'] for o in m) / 120:.3f}"
                     f" first 30 {mean(o['d_first30'] for o in m) / 30:.3f}"
                     f" | D from established alone {mean(o['d_alone'] for o in m):.3f}"
                     f" as she acts {mean(o['d_acting'] for o in m):.3f}"
                     f" | A alone {mean(o['a_alone'] for o in m):.3f} acts {mean(o['a_acting'] for o in m):.3f}"
                     f" | memories {mean(o['memories'] for o in m):.2f}"
                     f" | branches {sum(o['events'].get('branch', 0) for o in m)}"
                     f" forgot {sum(o['events'].get('forgot', 0) for o in m)}\n")
    print(text)
    (HERE / "dev" / f"near-{'-'.join(arms)}.txt").write_text(text)


if __name__ == "__main__":
    main(sys.argv[1:])
