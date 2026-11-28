"""Audit step 3: checks that need the implementer's own functions (imported, never main()).

  A. Provenance: every saved task equals what env.World generates from the seed (all law fields).
  B. Development and final hidden laws disjoint; repeated components counted.
  C. Rerun all 576 final lifetimes with study.run_lifetime: logs, success, checkpoints byte-equal.
  D. verify.check_row tamper tests: does the independent replay catch a wrong claim?
  E. T6 checker mutation tests: can Knowledge.violations() fail on a real run?
  F. Ablations on stable checkpoints: are both kinds of knowledge needed by the probes?
  G. Development seeds 10001-10012 under the frozen code (claim in DEVELOPMENT.md).

Run from Project-Baby:  py -3.12 -B stage10/audit/a3_checks.py
Writes stage10/audit/a3_checks.json only.
"""
import gzip
import json
import pickle
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))
from audit_common import ARMS, CONDITIONS, FAMILIES, FINAL, RESULTS, interval  # noqa: E402

from stage10 import learner as learner_module  # noqa: E402
from stage10.env import World  # noqa: E402
from stage10.learner import Knowledge  # noqa: E402
from stage10.study import DEVELOPMENT, probe, run_lifetime  # noqa: E402
from stage10.verify import check_row  # noqa: E402

DEV = tuple(range(10001, 10013))


def norm(x):
    return json.loads(json.dumps(x))


def lawd(law):
    return norm(dict(axis=law.axis, choice=law.choice, gate_axis=law.gate_axis, gate=law.gate))


def load(key):
    with gzip.open(RESULTS / ("%s-%s-%d-%s.json.gz" % key), "rt") as handle:
        return json.load(handle)


def rerun(key):
    data = load(key)
    _, again = run_lifetime(key)
    c = Counter()
    for part in ("episodes", "probes"):
        c["rows"] += len(data[part])
        c["row_count_differs"] += len(data[part]) != len(again[part])
        for a, b in zip(data[part], again[part]):
            b = norm({k: v for k, v in b.items() if k != "slowest_decision_s"})
            a = {k: v for k, v in a.items() if k != "slowest_decision_s"}
            c["row_differs"] += a != b
    for k in ("peak_bytes", "violations", "stats", "contexts", "actions"):
        c[k + "_differs"] += norm(again[k]) != data[k]
    if key[3] == "baby":
        stored = (RESULTS / "checkpoints" / ("%s-%s-%d-%s.pkl" % key)).read_bytes()
        c["checkpoint_bytes_differ"] += stored != again["checkpoint"]
    # provenance against World, all fields
    family, condition, L, arm = key
    world = World(family, L)
    for row in data["episodes"] + data["probes"]:
        if "kind" in row:
            scene = world.scene(row["kind"], row["index"])
            law = world.a if row["when"] in ("before", "end") else world.b
        else:
            scene, law = world.scene("train", row["index"]), world.law(condition, row["index"])
        ok = (norm(scene.targets) == row["targets"] and norm(scene.goals) == row["goals"]
              and norm(scene.items) == row["items"] and lawd(law) == row["law"])
        c["provenance_differs"] += not ok
    return dict(c)


def dev_lifetime(key):
    _, run = run_lifetime(key)
    run.pop("checkpoint")
    return key, norm(run)


def main():
    out = {}
    # ---- B ---------------------------------------------------------------------------
    laws = {}
    for f in FAMILIES:
        for L in DEV + FINAL:
            w = World(f, L)
            laws[f, L] = (json.dumps(lawd(w.a)), json.dumps(lawd(w.b)), w)
    b = Counter()
    for f in FAMILIES:
        fin = [laws[f, L][0] for L in FINAL] + [laws[f, L][1] for L in FINAL]
        dev = [laws[f, L][0] for L in DEV] + [laws[f, L][1] for L in DEV]
        b[f"{f}_final_laws_AB_distinct"] = len(set(fin))
        b[f"{f}_final_laws_also_in_development"] = len(set(fin) & set(dev))
    allfin = [laws[f, L][i] for f in FAMILIES for L in FINAL for i in (0, 1)]
    alldev = [laws[f, L][i] for f in FAMILIES for L in DEV for i in (0, 1)]
    b["all_final_distinct_across_families"] = len(set(allfin))
    b["any_final_in_any_development"] = len(set(allfin) & set(alldev))
    # components
    def gate_sig(w):
        return (w.a.gate_axis, w.a.gate)
    def choice_sigs(w):
        return {(s, w.a.axis[s], w.a.choice[s]) for s in (0, 1)} | {(s, w.b.axis[s], w.b.choice[s]) for s in (0, 1)}
    devg = {gate_sig(laws[f, L][2]) for f in FAMILIES for L in DEV}
    devc = set().union(*(choice_sigs(laws[f, L][2]) for f in FAMILIES for L in DEV))
    b["final_worlds_whose_prerequisite_structure_appeared_in_development"] = sum(
        gate_sig(laws[f, L][2]) in devg for f in FAMILIES for L in FINAL)
    b["final_worlds_with_a_choice_table_seen_in_development"] = sum(
        bool(choice_sigs(laws[f, L][2]) & devc) for f in FAMILIES for L in FINAL)
    b["distinct_prerequisite_structures_among_48_final_worlds"] = len(
        {gate_sig(laws[f, L][2]) for f in FAMILIES for L in FINAL})
    b["same_axis_decides_changed_choice_and_gate"] = sum(
        laws[f, L][2].a.axis[laws[f, L][2].step_changed] == laws[f, L][2].a.gate_axis
        for f in FAMILIES for L in FINAL)
    b["one_axis_decides_both_steps_and_gate"] = sum(
        len({laws[f, L][2].a.axis[0], laws[f, L][2].a.axis[1], laws[f, L][2].a.gate_axis}) == 1
        for f in FAMILIES for L in FINAL)
    # held-out pairs never in training scenes, by generator (final seeds, 60 train scenes)
    for f in FAMILIES:
        for L in FINAL:
            w = laws[f, L][2]
            held = set(w.held_out)
            train = {m for i in range(60) for m in w.scene("train", i).targets}
            b["heldout_pair_in_training_scene"] += len(held & train)
            for kind in ("combo", "unaffected"):
                b[f"heldout_pair_in_{kind}_probe"] += sum(
                    bool(held & set(w.scene(kind, i).targets)) for i in range(20))
    out["B_laws"] = dict(b)
    print("B", dict(b))

    # ---- A + C -----------------------------------------------------------------------
    keys = [(f, c, L, a) for f in FAMILIES for c in CONDITIONS for L in FINAL for a in ARMS]
    with ProcessPoolExecutor(max_workers=8) as pool:
        tot = Counter()
        for c in pool.map(rerun, keys, chunksize=4):
            tot.update(c)
        out["AC_rerun"] = dict(tot)
        print("A+C", dict(tot))

        # ---- G -----------------------------------------------------------------------
        dkeys = list(product(FAMILIES, CONDITIONS, DEV, ARMS))
        dev = dict(pool.map(dev_lifetime, dkeys, chunksize=4))
    assert DEVELOPMENT == DEV

    def mean(f, c, arm, pick):
        return interval([sum(r["success"] for r in pick(dev[f, c, L, arm])) / len(pick(dev[f, c, L, arm]))
                         for L in DEV])

    def pr(kind, when):
        return lambda run: [r for r in run["probes"] if r["kind"] == kind and r["when"] == when]

    g = {}
    for arm in ARMS:
        for f in FAMILIES:
            for kind in ("combo", "layout"):
                g[f"{arm}/{f}/{kind}"] = mean(f, "stable", arm, pr(kind, "end"))
            for c in ("sudden", "gradual"):
                g[f"{arm}/{f}/{c}/50-59"] = mean(f, c, arm, lambda run: run["episodes"][50:60])
                g[f"{arm}/{f}/{c}/unaffected_after"] = mean(f, c, arm, pr("unaffected", "after"))
            g[f"{arm}/{f}/return/40-59"] = mean(f, "return", arm, lambda run: run["episodes"][40:60])
    combos = [r for f in FAMILIES for L in DEV for r in dev[f, "stable", L, "baby"]["probes"]
              if r["kind"] == "combo" and r["success"]]
    g["T2_share"] = sum(r["two_sources"] for r in combos) / len(combos)
    g["violations"] = sum(r["violations"] for k, r in dev.items() if k[3] == "baby")
    out["G_development"] = g
    print("G", json.dumps({k: v for k, v in g.items() if k.startswith("baby") or k.startswith("T2") or k == "violations"}, indent=0))

    # ---- D ---------------------------------------------------------------------------
    d = Counter()
    sample = [("bench", "stable", 20001, "baby"), ("yard", "return", 20007, "baby"),
              ("yard", "sudden", 20013, "conventional"), ("bench", "gradual", 20020, "blank")]

    def caught(family, row):
        try:
            check_row(family, row)
        except (AssertionError, ValueError, IndexError, TypeError):
            return True
        return False

    for key in sample:
        data = load(key)
        for row in data["episodes"] + data["probes"]:
            d["rows"] += 1
            d["untampered_rejected"] += caught(key[0], row)
            t = deepcopy(row); t["success"] = not t["success"]
            d["flipped_success_caught"] += caught(key[0], t)
            t = deepcopy(row); t["solved"] = not t["solved"]
            d["flipped_solved_caught"] += caught(key[0], t)
            t = deepcopy(row); t["shortest"] += 2
            d["inflated_shortest_caught"] += caught(key[0], t)
            if row["log"]:
                t = deepcopy(row); t["log"][-1][-1] ^= 1
                d["flipped_last_outcome_caught"] += caught(key[0], t)
                d["rows_with_log"] += 1
            if not row["success"] and row["solved"]:
                # claim success by deleting failed actions from the log
                t = deepcopy(row)
                t["log"] = [a for a in t["log"] if a[-1] or a[0] == "take"]
                t["success"] = True
                d["failed_rows"] += 1
                d["deleted_failures_claim_success_caught_by_check_row"] += caught(key[0], t)
    out["D_verify_tamper"] = dict(d)
    print("D", dict(d))

    # ---- E ---------------------------------------------------------------------------
    e = {}
    # direct tampering of real end-of-life rules
    c = Counter()
    for f in FAMILIES:
        for L in FINAL:
            lr = pickle.loads((RESULTS / "checkpoints" / f"{f}-sudden-{L}-baby.pkl").read_bytes())
            c["checkpoints"] += 1
            c["clean_checkpoint_flagged"] += lr.violations() > 0
            for ci, ctx in enumerate(lr.contexts):
                for key in list(ctx.choice):
                    if ctx.choice[key].bit_count() == 1:
                        t = deepcopy(lr)
                        t.contexts[ci].choice[key] = (ctx.choice[key] << 1) & 15 or 1
                        c["rule_flips_tried"] += 1
                        c["rule_flips_flagged"] += t.violations() > 0
                        break
                for m in list(ctx.gate):
                    gone = [g_ for g_, _ in ctx.gate_proof.get(m, []) if g_]
                    if gone:
                        t = deepcopy(lr)
                        t.contexts[ci].gate[m] |= gone[0]
                        c["gate_flips_tried"] += 1
                        c["gate_flips_flagged"] += t.violations() > 0
                        break
    e["direct_tamper"] = dict(c)
    # end-to-end: a learner that overwrites a contradicted rule and keeps its old evidence
    original = Knowledge.advanced

    def sloppy(self, step, marking, choice, met, episode):
        mask = self.choice.get((step, marking), 15)
        if not mask >> choice & 1:
            self.choice[step, marking] = 1 << choice
            self.proof.setdefault((step, marking), []).append((choice, True, episode))
            return
        return original(self, step, marking, choice, met, episode)

    Knowledge.advanced = sloppy
    try:
        v = [run_lifetime((f, "sudden", L, "baby"))[1]["violations"]
             for f in FAMILIES for L in (20001, 20002, 20003)]
    finally:
        Knowledge.advanced = original
    e["sloppy_learner_violations_per_sudden_lifetime"] = v
    v2 = [run_lifetime((f, "sudden", L, "baby"))[1]["violations"]
          for f in FAMILIES for L in (20001, 20002, 20003)]
    e["restored_learner_violations"] = v2
    out["E_T6_can_fail"] = e
    print("E", e)

    # ---- F ---------------------------------------------------------------------------
    fz = Counter()
    for f in FAMILIES:
        for L in FINAL:
            world = World(f, L)
            base = pickle.loads((RESULTS / "checkpoints" / f"{f}-stable-{L}-baby.pkl").read_bytes())
            for name in ("intact", "no_prerequisite_knowledge", "no_choice_knowledge"):
                lr = deepcopy(base)
                for ctx in lr.contexts:
                    if name == "no_prerequisite_knowledge":
                        ctx.gate, ctx.gate_proof = {}, {}
                    if name == "no_choice_knowledge":
                        ctx.choice, ctx.proof = {}, {}
                for kind in ("combo", "layout"):
                    rows = probe(lr, world, kind, world.a)
                    fz[f"{name}/{f}/{kind}/n"] += len(rows)
                    fz[f"{name}/{f}/{kind}/success"] += sum(r["success"] for r in rows)
    out["F_ablation"] = dict(fz)
    for k in sorted(fz):
        print("F", k, fz[k])

    (HERE / "a3_checks.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
