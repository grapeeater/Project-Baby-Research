"""Development only: is the transfer rule sound, judged without Baby's own results?

py -3.12 -m stage18b.dev_statistic [D worlds] [seeds]

Only control learners are used, on used worlds. Each is compared with a learner new to D on the same
D world, seed and questions:

  none    a learner new to D too, but given other training tasks: no transfer at all
  f0.5, f1, f3   handed a random 0.5%, 1% or 3% of the true prerequisite and lock facts (the whole
          rules can be rebuilt from half the facts, so a half is no partial transfer at all)
  all     handed all of them (the ceiling arm of the registered run)

Then many studies of 8 D worlds x 6 seeds are drawn, each world and seed with replacement, and
each rule is applied with `none` or `half` or `all` standing in for her. A sound rule almost never
passes `none`, rarely passes `half` and almost always passes `all`. The Stage XVIII rule (tasks
until the pooled curve reaches 90%) is run on the same draws for comparison.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path
from random import Random

import numpy as np

from stage17.devlocks import locked
from stage18 import measure as old
from stage18.dev_transfer import NAMES
from stage18.eligibility import AGREE, agreement
from stage18.learner import Persisting
from stage18.run import TRANSFER, Transfer, knowing, probe, probe_scenes, scene_for, train
from stage18b import measure

HERE = Path(__file__).resolve().parent
ARMS = ("new", "none", "f0.5", "f1", "f3", "all")
WORLDS, SEEDS, DRAWS = 8, 6, 2000


def d_worlds(count):
    rng = Random("xviiib-statistic")
    out = []
    while len(out) < count:
        a, x = rng.sample(NAMES, 2)
        if (a, x) in out:
            continue
        made = [locked(n, s) for n in (a, x) for s in (72001, 72002)]
        if all(made) and all(agreement(made[i], made[i + 2]) < AGREE for i in (0, 1)):
            out.append((a, x))
    return out


def curve(task):
    a, x, seed, arm = task
    rules = Transfer(locked(a, 72001 + (seed % 2)), locked(x, 72001 + (seed % 2)))
    name = f"{a}+{x}"
    if arm == "all" or arm.startswith("f"):
        learner = knowing(rules)
        if arm != "all":
            share = float(arm[1:]) / 100
            rng = Random(f"xviiib-part/{name}/{seed}")
            for relation in (learner.relations, learner.locking):
                relation.yes = {p for p in sorted(relation.yes) if rng.random() < share}
                relation.no = {p for p in sorted(relation.no) if rng.random() < share}
    else:
        learner = Persisting("baby")
    phase = "other" if arm == "none" else "curve"
    seen = set()
    scenes = probe_scenes(rules, name, seed, seen)
    points = [probe(deepcopy(learner), rules, scenes)[0]]
    for index in range(TRANSFER):
        train(learner, rules, scene_for(rules, name, seed, phase, index), seen)
        points.append(probe(learner, rules, scenes)[0])
    return points


def old_rule(tables):
    """Stage XVIII: tasks until the pooled curve reaches 90% (80% of the ceiling's saving, and a
    resampled lower bound above zero; fewer resamples than registered, for speed)."""
    new, mine, top = tables
    base, hers, best = old.count(new), old.count(mine), old.count(top)
    if not (old.reaches(new.mean(0)) is not None and old.reaches(top.mean(0)) is not None
            and base > best and old.reaches(mine.mean(0)) is not None
            and 5 * (base - hers) >= 4 * (base - best)):
        return False
    rng = np.random.default_rng(80_000)
    picks = rng.integers(0, len(new), (200, len(new)))
    drawn = [old.saved(old.count(mine[p]), old.count(new[p])) for p in picks]
    return np.percentile(drawn, 2.5) > 0


def paired_rule(tables):
    new, mine, top = (t.reshape(WORLDS, SEEDS, -1)[:, :, 1:].mean(2) for t in tables)
    h, h_low, _ = measure.interval(list((mine - new).mean(1)))
    t, t_low, _ = measure.interval(list((top - new).mean(1)))
    return t_low > 0, h_low > 0, t_low > 0 and h_low > 0 and 5 * h >= 4 * t


def main(argv):
    count = int(argv[0]) if argv else 32
    seeds = int(argv[1]) if len(argv) > 1 else SEEDS
    worlds = d_worlds(count)
    tasks = [(a, x, 83001 + i, arm) for a, x in worlds for i in range(seeds) for arm in ARMS]
    with ProcessPoolExecutor(max_workers=8) as pool:
        points = list(pool.map(curve, tasks, chunksize=1))
    data = np.array(points).reshape(count, seeds, len(ARMS), TRANSFER + 1)
    (HERE / "dev").mkdir(exist_ok=True)
    stamp = 1
    while (HERE / "dev" / f"statistic-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"statistic-{stamp}.json").write_text(
        json.dumps(dict(worlds=worlds, arms=ARMS, curves=data.tolist())))
    print("raw", f"dev/statistic-{stamp}.json")
    scores = data[:, :, :, 1:].mean(3)
    for i, arm in enumerate(ARMS[1:], 1):
        gain = (scores[:, :, i] - scores[:, :, 0]).mean(1)
        print(f"{arm:5} gain over {count} D worlds: mean {gain.mean():+.3f}, sd between worlds"
              f" {gain.std(ddof=1):.3f}, worst {gain.min():+.3f}, best {gain.max():+.3f}")
    rng = np.random.default_rng(1)
    result = {arm: dict(paired=0, old=0, above_zero=0, measurable=0) for arm in ARMS[1:]}
    for _ in range(DRAWS):
        chosen = rng.choice(count, WORLDS, replace=False)
        which = rng.integers(0, seeds, (WORLDS, SEEDS))
        block = np.concatenate([data[w, which[j]] for j, w in enumerate(chosen)])
        for i, arm in enumerate(ARMS[1:], 1):
            tables = block[:, 0], block[:, i], block[:, -1]
            measurable, above, passes = paired_rule(tables)
            result[arm]["paired"] += passes
            result[arm]["above_zero"] += above
            result[arm]["measurable"] += measurable
            result[arm]["old"] += old_rule(tables)
    print(f"share of {DRAWS} drawn studies (8 D worlds x {SEEDS} seeds):")
    whole = (scores[:, :, -1] - scores[:, :, 0]).mean()
    for i, (arm, counts) in enumerate(result.items(), 1):
        print(f"  {arm:5} share of the ceiling's gain {(scores[:, :, i] - scores[:, :, 0]).mean() / whole:5.2f}",
              {k: round(float(v) / DRAWS, 3) for k, v in counts.items()})


if __name__ == "__main__":
    main(sys.argv[1:])
