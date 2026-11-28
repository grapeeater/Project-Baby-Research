"""Supplementary checks.  py -3.12 stage11/audit/supplement.py   (writes out_supplement.json)"""
import json
import pickle
from collections import Counter, defaultdict
from random import Random

import numpy as np

from audit_common import (ALL, ARMS, AUDIT, FAMILIES, RESULTS, SEEDS, boot, load, make_family,
                          needed_indices, rescore)

out = {}

# 1. interface checks of the sealed family on the final seeds (env.check_family is read-only)
from stage11.env import build_scene, check_family
from stage11.families import Alpha, Beta
from stage11.sealed.family import Sealed
out["check_family_final_seeds"] = {n: check_family(c, SEEDS)[:5] for n, c in
                                   (("alpha", Alpha), ("beta", Beta), ("sealed", Sealed))}
dens = {}
for name in FAMILIES:
    d, ch = [], []
    for seed in SEEDS:
        f = make_family(name, seed)
        d.append(sum(f.requires(t, u) for t in ALL for u in ALL if t != u) / (64 * 63))
        ch.append(np.mean([f.right(False, s, t) != f.right(True, s, t) for s in (0, 1) for t in ALL]))
    dens[name] = dict(prereq_density=[min(d), max(d)], changed_choices=[float(min(ch)), float(max(ch))])
out["family_statistics"] = dens

# 2. how often the pre-freeze harness fallback (redraw of a training scene) fired
redraw = Counter()
for name in FAMILIES:
    for seed in SEEDS:
        f = make_family(name, seed)
        for index in range(180):
            rng = Random(f"train/{name}/{seed}/{index}")
            if build_scene(f, rng, rng.randrange(1, 4)) is None:
                redraw[name] += 1
out["training_scene_redraws"] = dict(redraw)

# 3. expressibility of each seed's true prerequisite relation in the learner's language
from stage11.learner import pair_bit, space
expr = {}
for name in FAMILIES:
    exact = sub = 0
    for seed in SEEDS:
        f = make_family(name, seed)
        truth = 0
        for t in ALL:
            for u in ALL:
                if t != u and f.requires(t, u):
                    truth |= pair_bit(t, u)
        exact += any(m == truth for m, _ in space())
        sub += any(m & truth == truth for m, _ in space())      # some hypothesis covers all true pairs
    expr[name] = dict(exactly_expressible=exact, some_superset_hypothesis=sub)
out["expressibility"] = expr
out["hypothesis_space_size"] = len(space())

# 4. sealed probes: success against whether every needed prerequisite pair was a proven fact
tab = defaultdict(lambda: [0, 0])
for name in FAMILIES:
    for seed in SEEDS:
        f = make_family(name, seed)
        learner = pickle.loads((RESULTS / "checkpoints" / f"{name}-stable-{seed}-baby.pkl").read_bytes())
        data = load(name, "stable", seed, "baby")
        for p in data["probes"]:
            targets = [tuple(t) for t in p["targets"]]
            need = needed_indices(f, targets, p["goals"])
            pairs = [(targets[i], targets[j]) for i in need for j in need
                     if i != j and f.requires(targets[i], targets[j])]
            proven = all(learner.relations.yes & pair_bit(t, u) for t, u in pairs)
            cell = tab[f"{name}/{'all needed pairs proven' if proven else 'some needed pair unproven'}"]
            cell[0] += 1
            cell[1] += rescore(f, p)["success"]
out["probe_success_by_pair_knowledge"] = {k: dict(n=v[0], success=v[1] / v[0]) for k, v in tab.items()}

# 5. per-family paired comparison for the two C5 comparisons, and position within the block
def fails(name, arm, seed, cache={}):
    key = (name, arm, seed)
    if key not in cache:
        f = make_family(name, seed)
        cache[key] = [rescore(f, e)["success"] for e in load(name, "alternate", seed, arm)["episodes"]]
    return sum(not s for s in cache[key][120:180])


per = {}
for name in FAMILIES:
    for other in ("conventional", "ablated"):
        diff = [fails(name, other, s) - fails(name, "baby", s) for s in SEEDS]
        per[f"{name}/{other}-baby"] = boot(diff)
out["C5_per_family_paired_difference"] = per
# leave-one-family-out for C5a
out["C5a_without_sealed"] = boot([np.mean([fails(n, "conventional", s) - fails(n, "baby", s)
                                           for n in ("alpha", "beta")]) for s in SEEDS])

# 6. sealed: success by position in block, split by whether the change touches the task
pos = defaultdict(lambda: [0, 0])
for name in FAMILIES:
    for seed in SEEDS:
        f = make_family(name, seed)
        eps = load(name, "alternate", seed, "baby")["episodes"]
        for index in range(120, 180):
            e = eps[index]
            targets = [tuple(t) for t in e["targets"]]
            need = needed_indices(f, targets, e["goals"])
            aff = any(f.right(False, s, targets[i]) != f.right(True, s, targets[i])
                      for i in need for s in (0, 1))
            k = (index - 120) % 10
            cell = pos[f"{name}/{'affected' if aff else 'unaffected'}/{'first3' if k < 3 else 'rest'}"]
            cell[0] += 1
            cell[1] += rescore(f, e)["success"]
out["alternate_success_by_position"] = {k: dict(n=v[0], success=round(v[1] / v[0], 4))
                                        for k, v in sorted(pos.items())}

# 7. timing recorded
out["final_run_seconds"] = json.loads((RESULTS / "summary.json").read_text())["seconds"]
(AUDIT / "out_supplement.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
print(json.dumps(out, indent=1, default=float))
