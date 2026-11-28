"""Stage IX lifetime study. The rules are in PROTOCOL.md.

py -3.12 -m stage9.study development
py -3.12 -m stage9.study formal        after selection.json is committed
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from stage4.history_learner import HistoryLearner
from stage4.history_world import _board
from stage5.learner import Learner
from stage8.learner import LifetimeBoardLearner, SizePrior
from stage8.study import (BLOCK, BOARDS, TYPES, bootstrap_ratio, families, reliability,
                          run_board)
from stage9.learner import MECHANISMS, Lifetime

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ARMS = ("baby", "blank", "stage5", "control")
DEVELOPMENT = (8101, 8102, 8103)
FORMAL = tuple(range(9101, 9111))
HAZARDS = (0.001, 0.003, 0.01)
THRESHOLDS = (0.995, 0.999)
LATE = slice(300, 600)
SHIFTED = slice(200, 400)
BEFORE = slice(150, 200)
AFTER = slice(450, 600)
WORKERS = 8
CODE = ("stage9/PROTOCOL.md", "stage9/__init__.py", "stage9/learner.py", "stage9/study.py",
        "stage9/test_learner.py", "stage8/learner.py", "stage8/study.py")
CHOSEN = ("stage9/selection.json", "stage9/development/development.json")


def run_lifetime(task):
    kind, lifetime, arm, setting = task
    mechanism, hazard, threshold = setting
    life = Lifetime(mechanism, hazard, threshold) if arm == "baby" else None
    rows = []
    for k, family in enumerate(families(kind, lifetime)):
        seed = lifetime * 1000 + k
        board, _ = _board(seed, family, 0)
        before = worlds = None
        if arm == "baby":
            before = life.prior.probs().tolist()
            worlds = len(life.prior.worlds)
            model = life.new_board()
        elif arm == "blank":
            prior = SizePrior()
            before = prior.probs().tolist()
            model = LifetimeBoardLearner(prior, threshold)
        elif arm == "stage5":
            model = Learner("consistent")
        elif arm == "control":
            model = HistoryLearner("version")
        else:
            raise ValueError("Unknown arm " + str(arm))
        cost, wrong, survivors = run_board(model, board)
        if arm == "baby":
            life.finish(model)
        rows.append(dict(k=k, seed=seed, family=family,
                         board=[board.start, board.transitions, board.lights],
                         cost=cost, failed=wrong > 0, wrong_words=wrong,
                         survivors=survivors, prior=before, worlds=worlds))
    remembered = None if life is None else [list(w) for w in life.prior.worlds]
    return task, rows, remembered


def costs(data, kind, arm, lifetimes, part=slice(None)):
    """Summed cost per lifetime."""
    return [sum(r["cost"] for r in data[kind, L, arm][part]) for L in lifetimes]


def failed(data, kind, arm, lifetimes, part=slice(None)):
    return sum(r["failed"] for L in lifetimes for r in data[kind, L, arm][part])


def recovery_ratio(data, lifetimes):
    after = [v / (AFTER.stop - AFTER.start)
             for v in costs(data, "shift", "baby", lifetimes, AFTER)]
    before = [v / (BEFORE.stop - BEFORE.start)
              for v in costs(data, "shift", "baby", lifetimes, BEFORE)]
    return bootstrap_ratio(after, before)


def assess(data, lifetimes):
    """Development measures, eligibility E1-E6 and score for one setting."""
    def total(arm, kind=None, part=slice(None)):
        kinds = TYPES if kind is None else (kind,)
        return sum(sum(costs(data, k, arm, lifetimes, part)) for k in kinds)

    boards = len(TYPES) * len(lifetimes) * BOARDS
    overall = sum(failed(data, k, "baby", lifetimes) for k in TYPES)
    shifted = failed(data, "shift", "baby", lifetimes, SHIFTED)
    ternary = failed(data, "ternary", "baby", lifetimes, LATE)
    against = {k: total("baby", k) / total("control", k) for k in TYPES}
    saving = {o: 1 - total("baby", "binary", LATE) / total(o, "binary", LATE)
              for o in ("control", "blank")}
    recovery = recovery_ratio(data, lifetimes)["estimate"]
    cost_ratio = total("baby") / total("control")
    checks = dict(E1=overall <= 18, E2=shifted <= 3, E3=ternary == 0,
                  E4=max(against.values()) <= 1.02, E5=min(saving.values()) >= 0.10,
                  E6=recovery <= 1.02)
    return dict(boards=boards, failed=overall, shifted_failed=shifted,
                ternary_late_failed=ternary, cost_against_control=against,
                late_binary_saving=saving, recovery=recovery, cost_ratio=cost_ratio,
                mean_cost=total("baby") / boards,
                score=cost_ratio + max(0.0, recovery - 1) + 100 * overall / boards,
                checks=checks, eligible=all(checks.values()))


def choose(table):
    eligible = [row for row in table if row["eligible"]]
    return min(eligible, default=None,
               key=lambda r: (r["score"], -r["threshold"], r["hazard"],
                              MECHANISMS.index(r["mechanism"])))


def summarize(data, lifetimes):
    """data[(kind, lifetime, arm)] = rows. Gates G1-G5."""
    def ratio(kind, other, part=slice(None)):
        return bootstrap_ratio(costs(data, kind, "baby", lifetimes, part),
                               costs(data, kind, other, lifetimes, part))

    def saving(other):
        r = ratio("binary", other, LATE)
        return dict(estimate=1 - r["estimate"], low=1 - r["high"], high=1 - r["low"])

    n = len(lifetimes)
    cells = {}
    for kind in TYPES:
        for arm in ARMS:
            rows = [r for L in lifetimes for r in data[kind, L, arm]]
            cells[f"{kind}/{arm}"] = dict(
                mean_cost=float(np.mean([r["cost"] for r in rows])),
                failed_boards=sum(r["failed"] for r in rows),
                wrong_words=sum(r["wrong_words"] for r in rows),
                curve=[float(np.mean([r["cost"] for L in lifetimes
                                      for r in data[kind, L, arm][start:start + BLOCK]]))
                       for start in range(0, BOARDS, BLOCK)],
                failures=[dict(lifetime=L, k=r["k"], family=r["family"], cost=r["cost"],
                               survivors=r["survivors"], wrong_words=r["wrong_words"],
                               prior=r["prior"])
                          for L in lifetimes for r in data[kind, L, arm] if r["failed"]])

    g1 = reliability(sum(cells[f"{k}/baby"]["failed_boards"] for k in TYPES),
                     n * len(TYPES) * BOARDS)
    g2 = {kind: ratio(kind, "control") for kind in TYPES}
    for value in g2.values():
        value["passed"] = bool(value["high"] <= 1.02)
    g3 = dict(against_control=saving("control"), against_blank=saving("blank"))
    late = failed(data, "ternary", "baby", lifetimes, LATE)
    shifted = reliability(failed(data, "shift", "baby", lifetimes, SHIFTED), n * 200)
    recovery = recovery_ratio(data, lifetimes)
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
            "G4": dict(late_failed=late, cost_ratio=g2["ternary"],
                       passed=bool(late == 0 and g2["ternary"]["passed"])),
            "G5": dict(shifted_reliability=shifted, recovery_ratio=recovery,
                       passed=bool(shifted["passed"] and recovery["estimate"] <= 1.05)),
        },
        "identical_boards_across_arms": identical,
    }


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def require_committed(paths):
    git("ls-files", "--error-unmatch", "--", *paths)
    dirty = git("status", "--porcelain", "--", *paths, "stage4", "stage5", "accounting.py")
    if dirty:
        raise SystemExit("Commit first:\n" + dirty)
    return git("rev-parse", "HEAD")


def development(pool):
    head = require_committed(CODE)
    target = HERE / "selection.json"
    if target.exists():
        raise SystemExit("selection.json already exists")
    out = HERE / "development"
    out.mkdir(exist_ok=False)
    settings = list(product(MECHANISMS, HAZARDS, THRESHOLDS))
    worlds = list(product(TYPES, DEVELOPMENT))
    tasks = [(kind, L, "baby", s) for s in settings for kind, L in worlds]
    tasks += [(kind, L, "blank", (None, None, t)) for t in THRESHOLDS for kind, L in worlds]
    tasks += [(kind, L, "control", (None, None, None)) for kind, L in worlds]
    results = {task: rows for task, rows, _ in pool.map(run_lifetime, tasks)}
    table = []
    for setting in settings:
        mechanism, hazard, threshold = setting
        data = {}
        for kind, L in worlds:
            data[kind, L, "baby"] = results[kind, L, "baby", setting]
            data[kind, L, "blank"] = results[kind, L, "blank", (None, None, threshold)]
            data[kind, L, "control"] = results[kind, L, "control", (None, None, None)]
        row = dict(mechanism=mechanism, hazard=hazard, threshold=threshold,
                   **assess(data, DEVELOPMENT))
        row["failures"] = [dict(type=kind, lifetime=L, k=r["k"], family=r["family"],
                                wrong_words=r["wrong_words"])
                           for kind, L in worlds for r in data[kind, L, "baby"] if r["failed"]]
        table.append(row)
        print(mechanism, hazard, threshold, "failed", row["failed"], "cost",
              round(row["cost_ratio"], 4), "recovery", round(row["recovery"], 4), "score",
              round(row["score"], 4), "eligible" if row["eligible"] else
              "no: " + ",".join(k for k, ok in row["checks"].items() if not ok))
    (out / "development.json").write_text(
        json.dumps(dict(commit=head, settings=table), indent=1) + "\n")
    best = choose(table)
    if best is None:
        raise SystemExit("No eligible setting. The protocol says: do not run formal.")
    selection = {key: best[key] for key in
                 ("mechanism", "hazard", "threshold", "score", "failed", "recovery",
                  "cost_ratio")}
    target.write_text(json.dumps(selection, indent=1) + "\n")
    print("selected", selection)


def formal(pool):
    head = require_committed(CODE + CHOSEN)
    selection = json.loads((HERE / "selection.json").read_text())
    setting = tuple(selection[key] for key in ("mechanism", "hazard", "threshold"))
    if set(DEVELOPMENT) & set(FORMAL):
        raise SystemExit("Development and formal lifetimes overlap")
    out = HERE / "results"
    out.mkdir(exist_ok=False)
    started = time.time()
    tasks = [(kind, L, arm, setting) for L in FORMAL for kind in TYPES for arm in ARMS]
    data, remembered = {}, {}
    for (kind, L, arm, _), rows, worlds in pool.map(run_lifetime, tasks):
        with open(out / f"{kind}-{L}-{arm}.jsonl", "x", newline="\n") as handle:
            handle.writelines(json.dumps(row) + "\n" for row in rows)
        data[kind, L, arm] = rows
        if worlds is not None:
            remembered[f"{kind}/{L}"] = worlds
        print(len(data), "/", len(tasks), kind, L, arm, flush=True)
    summary = summarize(data, FORMAL)
    summary["remembered_worlds"] = remembered
    development_seeds = {L * 1000 + k for L in DEVELOPMENT for k in range(BOARDS)}
    disjoint = not development_seeds & {r["seed"] for rows in data.values() for r in rows}
    summary["gates"]["G6"] = dict(
        commit_before_formal=head, results_directory_was_new=True, seeds_disjoint=disjoint,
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
        raise SystemExit("usage: py -3.12 -m stage9.study development|formal")
    with ProcessPoolExecutor(max_workers=WORKERS) as executor:
        modes[sys.argv[1]](executor)
