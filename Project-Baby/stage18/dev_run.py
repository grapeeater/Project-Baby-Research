"""Development only, used worlds. py -3.12 -m stage18.dev_run [seeds] [first seed]

A lifetime visits A, B, C, A, then D (A's prerequisites, another world's choices), unannounced.
"""
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import copy, deepcopy
from itertools import product
from pathlib import Path

from stage11.env import MAX_ACTIONS, TOP, Episode
from stage12 import study as xii
from stage17.explore import family
from stage17.learner import Planning
from stage18.explore import SETS, Shared
from stage18.learner import Persisting

VISIT = 120
PROBES = 20
CURVE = tuple(range(0, 31))
HERE = Path(__file__).resolve().parent


def frozen(learner):
    out = copy(learner)
    out.frozen = True
    return out


def probe_share(learner, rules, name, seed, seen):
    wins = 0
    for index in range(PROBES):
        scene = xii.probe_scene(rules, name, seed, "compose", index, seen)
        wins += xii.run_episode(frozen(learner), rules, scene, False, 0)["success"]
    return wins / PROBES


def false_count(rules, memory):
    bad = xii.false_facts(rules, memory["relations"])
    for context in memory["contexts"]:
        bad += sum(not mask >> rules.right(False, step, attrs) & 1
                   for (step, attrs), mask in context.own.items())
    return bad


def memory_false(learner, worlds):
    """Facts no single world can account for, summed over memories."""
    if not hasattr(learner, "worlds"):
        memories = [dict(relations=learner.relations, contexts=learner.contexts)]
    else:
        memories = learner.worlds + ([learner.searching['scratch']] if learner.searching else [])
    total = 0
    for memory in memories:
        total += min(false_count(rules, memory) for rules in worlds)
    return total


def kept_false(learner, worlds):
    """False facts in knowledge she keeps: every other memory, and the settled one as confirmed."""
    kept = [m for i, m in enumerate(learner.worlds)
            if learner.searching or i != learner.home or learner.confirmed is None]
    if not learner.searching and learner.confirmed is not None:
        kept.append(learner.confirmed)
    return sum(min(false_count(rules, m) for rules in worlds) for m in kept)


def train(learner, rules, name, seed, index, seen):
    scene = xii.training_scene(rules, name, seed, index)
    level = learner.level(scene)
    row = xii.run_episode(learner, rules, scene, False, MAX_ACTIONS)
    learner.finish(level, row["solved"], len(scene.targets))
    seen.add(xii.needed_set(rules, scene))
    return row


def run(task):
    names, seed = task
    a, b, c, x = names
    worlds = [family(n, seed) for n in (a, b, c)]
    worlds.append(Shared(worlds[0], family(x, seed)))
    labels = [a, b, c, f"{a}+{x}"]
    seen = [set() for _ in worlds]
    learner = Persisting("baby")
    owner, visits, left = {}, [], None
    for visit, w in enumerate((0, 1, 2, 0, 3)):
        entry = dict(world=w)
        if visit in (3, 4):
            entry["probes_before"] = probe_share(learner, worlds[w], labels[w], seed, seen[w])
        if visit == 4:
            curve = {}
            ideal = Planning("baby")                  # given A's prerequisite facts: a ceiling
            ideal.relations = deepcopy(learner.worlds[learner.home]["relations"])
            ideal_seen = set()
            fresh = Persisting("baby")
            fresh_seen, mine, mine_seen = set(), copy_learner(learner), set(seen[3])
            done = 0
            for k in CURVE:
                for index in range(done, k):
                    train(mine, worlds[3], labels[3], seed, index, mine_seen)
                    train(fresh, worlds[3], labels[3], seed, index, fresh_seen)
                    train(ideal, worlds[3], labels[3], seed, index, ideal_seen)
                done = k
                curve[k] = (probe_share(mine, worlds[3], labels[3], seed, mine_seen),
                            probe_share(fresh, worlds[3], labels[3], seed, fresh_seen),
                            probe_share(ideal, worlds[3], labels[3], seed, ideal_seen))
            entry["curve"] = curve
        results, wrong, actions, memories, bad, kept = [], 0, 0, Counter(), 0, 0
        for index in range(VISIT):
            row = train(learner, worlds[w], labels[w], seed, visit * VISIT + index, seen[w])
            results.append(row["success"])
            home = learner.home if learner.searching is None else -1
            memories[home] += 1
            if index >= 5:
                actions += len(row["log"])
                used = learner.acting
                wrong += len(row["log"]) * (used is not None and owner.get(used, w) != w)
            if index < 30 or index % 10 == 9:
                kept = max(kept, kept_false(learner, worlds))
                bad = max(bad, memory_false(learner, worlds))
        for home, count in memories.items():
            if home >= 0 and home not in owner and count > VISIT / 2:
                owner[home] = w
        entry.update(first10=sum(results[:10]) / 10, late=sum(results[-30:]) / 30,
                     success=results, memories=len(learner.worlds), homes=dict(memories),
                     wrong=wrong / max(1, actions), false=bad,
                     kept_false=kept, end_false=memory_false(learner, worlds))
        if visit == 0:
            entry["probes_after"] = left = probe_share(learner, worlds[0], a, seed, seen[0])
        if visit == 2:
            entry["a_probes_after_bc"] = probe_share(learner, worlds[0], a, seed, seen[0])
        visits.append(entry)
    from accounting import resident_bytes
    from stage12.learner import library_bytes
    from stage13.learner import term_bytes
    size = int(resident_bytes(learner) + library_bytes() + term_bytes())
    return dict(sets=names, seed=seed, visits=visits, bytes=size,
                events=Counter(str(e if isinstance(e, str) else e[0]) for e in learner.events))


def copy_learner(learner):
    from copy import deepcopy
    return deepcopy(learner)


def mean(values):
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 3) if values else None


def main(argv):
    count = int(argv[0]) if argv else 1
    first = int(argv[1]) if len(argv) > 1 else 74001
    work = list(product(SETS, range(first, first + count)))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    stamp = 1
    while (HERE / "dev" / f"persist-{stamp}.json").exists():
        stamp += 1
    (HERE / "dev" / f"persist-{stamp}.json").write_text(json.dumps(rows))
    for v, label in enumerate(("A", "B", "C", "A again", "D")):
        cell = [r["visits"][v] for r in rows]
        print(f"{label:8}", {k: mean(c.get(k) for c in cell) for k in
                              ("first10", "late", "memories", "wrong", "false", "kept_false",
                               "end_false", "probes_before",
                               "probes_after", "a_probes_after_bc")})
    for label, which in (("mine", 0), ("new", 1), ("ceiling", 2)):
        pooled = [mean(r["visits"][4]["curve"][k][which] for r in rows) for k in CURVE]
        print("D", label, "reaches 90% at", next((k for k, v in zip(CURVE, pooled) if v >= 0.9), None),
              [round(v, 2) for v in pooled])
    for r in rows:
        print(r["sets"], r["seed"], "mem", r["visits"][-1]["memories"], "kept/end false",
              [(c["kept_false"], c["end_false"]) for c in r["visits"]], "ret",
              r["visits"][3]["probes_before"], r["visits"][3]["first10"], dict(r["events"]))
    print("peak bytes", max(r["bytes"] for r in rows))


if __name__ == "__main__":
    main(sys.argv[1:])
