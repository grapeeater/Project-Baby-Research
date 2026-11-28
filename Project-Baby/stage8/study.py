"""Stage VIII lifetime study.

py -3.12 -m stage8.study development   choose threshold and discount
py -3.12 -m stage8.study formal        run once, after selection.json is committed
"""
import json
import random
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product
from pathlib import Path

import numpy as np

from stage4.history_learner import HistoryLearner
from stage4.history_world import _board, training_words
from stage5.learner import Learner
from stage8.learner import Lifetime, LifetimeBoardLearner, SizePrior

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUDGET = 80
BOARDS = 600
BLOCK = 50
TYPES = ("binary", "ternary", "mixed", "shift")
ARMS = ("baby", "blank", "stage5", "control")
DEVELOPMENT = (8001, 8002, 8003)
FORMAL = tuple(range(9001, 9011))
THRESHOLDS = (0.99, 0.995, 0.999)
DISCOUNTS = (1.0, 0.98)
LATE = slice(300, 600)
SHIFTED = slice(200, 400)
RECOVERED = slice(450, 600)
DRAWS = 10_000
WORKERS = 8
FROZEN = ("stage8/__init__.py", "stage8/learner.py", "stage8/study.py",
          "stage8/test_learner.py", "stage8/selection.json", "stage8/HANDOFF.md",
          "stage8/AMENDMENT.md", "stage8/development/development.json")
MENU = training_words(4)


@lru_cache(maxsize=1)
def test_words():
    return tuple(w for n in range(5, 8) for w in product((0, 1, 2), repeat=n))


def families(kind, lifetime):
    if kind in ("binary", "ternary"):
        return [kind] * BOARDS
    if kind == "mixed":
        rng = random.Random(lifetime)
        return [rng.choice(("binary", "ternary")) for _ in range(BOARDS)]
    if kind == "shift":
        return ["binary"] * 200 + ["ternary"] * 200 + ["binary"] * 200
    raise ValueError("Unknown lifetime type " + str(kind))


def run_board(model, board):
    """The audit's acquisition loop, then scoring of the frozen learner."""
    remaining = BUDGET
    while remaining:
        word = model.choose_query(MENU, remaining)
        if word is None:
            break
        model.observe(word, board.read(word))
        remaining -= len(word) + 1
    wrong = sum(model.predict(w) != board.read(w) for w in test_words())
    return BUDGET - remaining, wrong, len(model.alive)


def run_lifetime(task):
    kind, lifetime, arm, threshold, discount = task
    life = Lifetime(threshold, discount) if arm == "baby" else None
    rows = []
    for k, family in enumerate(families(kind, lifetime)):
        seed = lifetime * 1000 + k
        board, _ = _board(seed, family, 0)
        prior = None
        if arm == "baby":
            prior, model = life.prior, life.new_board()
        elif arm == "blank":
            prior = SizePrior()
            model = LifetimeBoardLearner(prior, threshold)
        elif arm == "stage5":
            model = Learner("consistent")
        elif arm == "control":
            model = HistoryLearner("version")
        else:
            raise ValueError("Unknown arm " + str(arm))
        before = None if prior is None else prior.probs().tolist()
        cost, wrong, survivors = run_board(model, board)
        if arm == "baby":
            life.finish(model)
        rows.append(dict(k=k, seed=seed, family=family,
                         board=[board.start, board.transitions, board.lights],
                         cost=cost, failed=wrong > 0, wrong_words=wrong,
                         survivors=survivors, prior=before))
    final = None if life is None else life.prior.probs().tolist()
    return task, rows, final


def wilson(failures, n, z=1.959963984540054):
    p = failures / n
    centre = p + z * z / (2 * n)
    half = z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5
    return [max(0.0, (centre - half) / (1 + z * z / n)), (centre + half) / (1 + z * z / n)]


def bootstrap_ratio(numerators, denominators):
    """Paired ratio of means, resampling whole lifetimes."""
    num = np.asarray(numerators, dtype=float)
    den = np.asarray(denominators, dtype=float)
    picks = np.random.default_rng(80_000).integers(0, len(num), (DRAWS, len(num)))
    draws = num[picks].sum(1) / den[picks].sum(1)
    low, high = np.percentile(draws, [2.5, 97.5])
    return dict(estimate=float(num.sum() / den.sum()), low=float(low), high=float(high))


def reliability(failures, n):
    interval = wilson(failures, n)
    return dict(failed=failures, boards=n, rate=failures / n, wilson=interval,
                passed=bool(failures / n <= 0.005 and interval[1] <= 0.01))


def summarize(data, lifetimes):
    """data[(kind, lifetime, arm)] = rows."""
    def total(kind, arm, key, part=slice(None)):
        return [sum(r[key] for r in data[kind, L, arm][part]) for L in lifetimes]

    def ratio(kind_a, arm_a, kind_b, arm_b, part_a=slice(None), part_b=slice(None)):
        return bootstrap_ratio(total(kind_a, arm_a, "cost", part_a),
                               total(kind_b, arm_b, "cost", part_b))

    def saving(kind, other):
        r = ratio(kind, "baby", kind, other, LATE, LATE)
        return dict(estimate=1 - r["estimate"], low=1 - r["high"], high=1 - r["low"])

    n = len(lifetimes)
    cells = {}
    for kind in TYPES:
        for arm in ARMS:
            rows = [r for L in lifetimes for r in data[kind, L, arm]]
            curve = [float(np.mean([r["cost"] for L in lifetimes
                                    for r in data[kind, L, arm][start:start + BLOCK]]))
                     for start in range(0, BOARDS, BLOCK)]
            cells[f"{kind}/{arm}"] = dict(
                mean_cost=float(np.mean([r["cost"] for r in rows])),
                late_mean_cost=float(np.mean([r["cost"] for L in lifetimes
                                              for r in data[kind, L, arm][LATE]])),
                failed_boards=sum(r["failed"] for r in rows),
                wrong_words=sum(r["wrong_words"] for r in rows),
                curve=curve,
                failures=[dict(lifetime=L, k=r["k"], family=r["family"], cost=r["cost"],
                               survivors=r["survivors"], wrong_words=r["wrong_words"],
                               prior=r["prior"])
                          for L in lifetimes for r in data[kind, L, arm] if r["failed"]])

    g1 = reliability(sum(cells[f"{k}/baby"]["failed_boards"] for k in TYPES),
                     n * len(TYPES) * BOARDS)
    g2 = {kind: ratio(kind, "baby", kind, "control") for kind in TYPES}
    for value in g2.values():
        value["passed"] = bool(value["high"] <= 1.02)
    g3 = dict(against_control=saving("binary", "control"),
              against_blank=saving("binary", "blank"))
    ternary_late = sum(total("ternary", "baby", "failed", LATE))
    g4 = dict(late_failed=ternary_late, cost_ratio=g2["ternary"],
              passed=bool(ternary_late == 0 and g2["ternary"]["passed"]))
    shifted = reliability(sum(total("shift", "baby", "failed", SHIFTED)), n * 200)
    # Boards 450-599 and 300-599 have different lengths, so compare means.
    recovery = bootstrap_ratio(
        [v / 150 for v in total("shift", "baby", "cost", RECOVERED)],
        [v / 300 for v in total("binary", "baby", "cost", LATE)])
    # The handoff names no interval bound for the 5% rule: judge the estimate.
    g5 = dict(shifted_reliability=shifted, recovery_ratio=recovery,
              passed=bool(shifted["passed"] and abs(recovery["estimate"] - 1) <= 0.05))

    identical = all(
        [(r["seed"], r["family"], r["board"]) for r in data[kind, L, arm]]
        == [(r["seed"], r["family"], r["board"]) for r in data[kind, L, ARMS[0]]]
        for kind in TYPES for L in lifetimes for arm in ARMS[1:])
    return {
        "cells": cells,
        "gates": {
            "G1": g1,
            "G2": dict(types=g2, passed=all(v["passed"] for v in g2.values())),
            "G3": dict(**g3, passed=bool(g3["against_control"]["low"] >= 0.10
                                         and g3["against_blank"]["low"] >= 0.10)),
            "G4": g4,
            "G5": g5,
        },
        "identical_boards_across_arms": identical,
    }


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def committed_head():
    git("ls-files", "--error-unmatch", "--", *FROZEN)
    dirty = git("status", "--porcelain", "--", *FROZEN, "stage4", "stage5", "accounting.py")
    if dirty:
        raise SystemExit("Commit before the formal run:\n" + dirty)
    return git("rev-parse", "HEAD")


def development(pool):
    target = HERE / "selection.json"
    if target.exists():
        raise SystemExit("selection.json already exists")
    out = HERE / "development"
    out.mkdir(exist_ok=False)
    settings = list(product(THRESHOLDS, DISCOUNTS))
    tasks = [(kind, L, "baby", t, d) for t, d in settings for L in DEVELOPMENT for kind in TYPES]
    tasks += [(kind, L, "control", None, None) for L in DEVELOPMENT for kind in TYPES]
    results = {task: rows for task, rows, _ in pool.map(run_lifetime, tasks)}

    def describe(selected):
        rows = [r for task in selected for r in results[task]]
        return dict(boards=len(rows), mean_cost=float(np.mean([r["cost"] for r in rows])),
                    failed_boards=sum(r["failed"] for r in rows))

    table = []
    for t, d in settings:
        mine = [task for task in tasks if task[2:] == ("baby", t, d)]
        table.append(dict(threshold=t, discount=d, **describe(mine),
                          types={kind: describe([x for x in mine if x[0] == kind])
                                 for kind in TYPES},
                          failures=[dict(type=x[0], lifetime=x[1], k=r["k"],
                                         family=r["family"], wrong_words=r["wrong_words"])
                                    for x in mine for r in results[x] if r["failed"]]))
    control = describe([task for task in tasks if task[2] == "control"])
    (out / "development.json").write_text(
        json.dumps(dict(settings=table, control=control), indent=1) + "\n")
    # Cheapest setting without a failed board; ties go to the more cautious one.
    clean = [row for row in table if not row["failed_boards"]]
    best = min(clean, key=lambda r: (r["mean_cost"], -r["threshold"], -r["discount"]),
               default=None)
    for row in table:
        print(row["threshold"], row["discount"], "cost", round(row["mean_cost"], 4),
              "failed", row["failed_boards"])
    print("control", control)
    if best is None:
        raise SystemExit("No setting had zero failed boards; no selection written")
    selection = {key: best[key] for key in ("threshold", "discount", "mean_cost",
                                            "failed_boards", "boards")}
    selection["development_lifetimes"] = list(DEVELOPMENT)
    target.write_text(json.dumps(selection, indent=1) + "\n")
    print("selected", selection)


def formal(pool):
    head = committed_head()
    selection = json.loads((HERE / "selection.json").read_text())
    if set(DEVELOPMENT) & set(FORMAL):
        raise SystemExit("Development and formal lifetimes overlap")
    out = HERE / "results"
    out.mkdir(exist_ok=False)
    started = time.time()
    t, d = selection["threshold"], selection["discount"]
    tasks = [(kind, L, arm, t, d) for L in FORMAL for kind in TYPES for arm in ARMS]
    data, finals = {}, {}
    for (kind, L, arm, _, _), rows, final in pool.map(run_lifetime, tasks):
        with open(out / f"{kind}-{L}-{arm}.jsonl", "x", newline="\n") as handle:
            handle.writelines(json.dumps(row) + "\n" for row in rows)
        data[kind, L, arm] = rows
        if final is not None:
            finals[f"{kind}/{L}"] = final
        print(len(data), "/", len(tasks), kind, L, arm, flush=True)
    summary = summarize(data, FORMAL)
    summary["final_priors"] = finals
    development_seeds = {L * 1000 + k for L in DEVELOPMENT for k in range(BOARDS)}
    disjoint = not development_seeds & {r["seed"] for rows in data.values() for r in rows}
    summary["gates"]["G6"] = dict(
        commit_before_formal=head, results_directory_was_new=True,
        seeds_disjoint=disjoint,
        identical_boards=summary["identical_boards_across_arms"],
        passed=bool(disjoint and summary["identical_boards_across_arms"]))
    summary["selection"] = selection
    summary["seconds"] = time.time() - started
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for name, gate in summary["gates"].items():
        print(name, "pass" if gate["passed"] else "FAIL")


if __name__ == "__main__":
    modes = dict(development=development, formal=formal)
    if len(sys.argv) != 2 or sys.argv[1] not in modes:
        raise SystemExit("usage: py -3.12 -m stage8.study development|formal")
    with ProcessPoolExecutor(max_workers=WORKERS) as executor:
        modes[sys.argv[1]](executor)
