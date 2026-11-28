"""Audit step 2: drive the frozen learner through every registered lifetime with the AUDITOR'S
physics (common.apply), taking tasks from the saved records, and without env.Episode,
study.run_lifetime, study.probe or verify.

Checks, per lifetime:
  * the learner's actions and outcomes equal the saved log (learning episodes run with NO probes
    in between, so identical logs also show probes do not feed back into the lifetime);
  * frozen probes run one at a time on copies reproduce the saved probe logs;
  * T2 recomputed from the learner's own evidence records, under the coded definition and
    stricter readings;
  * T6: stored rules against (a) the learner's proof lists (own re-implementation), (b) the
    actual logged events of the episode each proof cites, (c) the hidden law of that episode;
  * decisions where retained contexts disagree (not reported by the implementer);
  * peak resident size.

Run from Project-Baby:  py -3.12 -B stage10/audit/a2_drive.py
Writes stage10/audit/a2_drive.json only.
"""
import json
import pickle
import sys
from collections import Counter, namedtuple
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))
from audit_common import (ARMS, CONDITIONS, FAMILIES, FINAL, RESULTS, apply, bfs_shortest,  # noqa: E402
                    needed_targets, right_choice)
import gzip  # noqa: E402

from accounting import resident_bytes  # noqa: E402
from stage10.learner import Knowledge, Learner, bit  # noqa: E402

S = namedtuple("S", "family targets goals items")


def scene_of(family, row):
    return S(family, tuple(tuple(m) for m in row["targets"]), tuple(row["goals"]), tuple(row["items"]))


def drive(learner, family, row, limit, watch=None):
    scene = scene_of(family, row)
    learner.start(scene)
    dials, held, log = (0,) * len(scene.targets), None, []
    for _ in range(limit):
        action = learner.choose(dials, held)
        if action is None:
            break
        if watch is not None and action[0] != "take":
            watch(learner, scene, dials, action)
        d2, h2, adv = apply(family, row, dials, held, list(action))
        learner.observe(dials, held, action, adv)
        log.append([*action, int(adv)])
        dials, held = d2, h2
        if all(dials[g] == 2 for g in scene.goals):
            break
    return log


def events_of(family, row):
    """(step, marking, choice, advanced, blocked) for every press/use in a saved log."""
    out = []
    dials, held = (0,) * len(row["targets"]), None
    g = row["law"]["gate_axis"]
    for *action, flag in row["log"]:
        if action[0] != "take":
            t = action[1]
            choice = action[2] if action[0] == "press" else held
            need = row["law"]["gate"][row["targets"][t][g]]
            blocked = need is not None and any(
                m[g] == need and dials[j] != 2 for j, m in enumerate(row["targets"]) if j != t)
            out.append((dials[t], tuple(row["targets"][t]), choice, bool(flag), blocked))
        dials, held, _ = apply(family, row, dials, held, action)
    return out


def check_rules(learner, laws, events, upto):
    """My re-implementation of 'no stored rule contradicts its own recorded evidence'."""
    c = Counter()
    # (d) beyond the protocol's words: the context in force at the end of the episode against
    # every outcome actually experienced in that episode, recorded by the learner or not
    for step, marking, choice, adv, blocked in events[upto]:
        mask = learner.know.choice.get((step, marking))
        if mask is None or step >= 2:
            continue
        c["experienced_outcomes_checked"] += 1
        if adv:
            c["current_rule_denies_an_advance_seen_this_episode"] += not (mask >> choice) & 1
        elif not blocked and (mask >> choice) & 1:
            c["current_rule_still_allows_choice_that_failed_unblocked"] += 1
            c["...and_the_rule_is_definite"] += mask.bit_count() == 1
    for ctx in learner.contexts:
        for (step, marking), mask in ctx.choice.items():
            proofs = ctx.proof.get((step, marking), [])
            c["choice_rules"] += 1
            c["rule_without_evidence"] += not proofs
            for choice, did, ep in proofs:
                c["proof_entries"] += 1
                c["rule_vs_own_proof"] += (did and not (mask >> choice) & 1) or \
                                          ((not did) and bool((mask >> choice) & 1))
                c["proof_from_future_episode"] += ep > upto
                # (b) the cited episode really contains that outcome
                c["proof_not_in_log"] += not any(
                    e[0] == step and e[1] == marking and e[2] == choice and e[3] == did
                    for e in events[ep])
                # (c) the evidence is true of the law that governed that episode
                truth = right_choice(laws[ep], step, marking) == choice
                c["proof_false_under_law"] += truth != did
        for marking, mask in ctx.gate.items():
            c["gate_rules"] += 1
            law = laws[0]
            need = law["gate"][marking[law["gate_axis"]]]
            true_bit = 1 if need is None else bit(law["gate_axis"], need)
            c["gate_mask_excludes_true_prerequisite"] += not mask & true_bit
            for gone, ep in ctx.gate_proof.get(marking, []):
                c["gate_mask_keeps_eliminated"] += bool(mask & gone)
                c["gate_proof_eliminated_truth"] += bool(gone & true_bit)
        for key in ctx.proof:
            c["proof_without_rule"] += key not in ctx.choice
    return c


def relation(know, step, marking):
    """(identity, first episode cited, first episode with a positive outcome)."""
    if (step, marking) in know.proof:
        p = know.proof[step, marking]
        pos = [e for _, did, e in p if did]
        return (step, "pair", marking), p[0][2], (min(pos) if pos else None)
    for axis in know.axes(step):
        keys = [k for k in know.proof if k[0] == step and k[1][axis] == marking[axis]]
        if keys:
            first = min(know.proof[k][0][2] for k in keys)
            pos = [e for k in keys for _, did, e in know.proof[k] if did]
            return (step, axis, marking[axis]), first, (min(pos) if pos else None)
    return None


def lifetime(key):
    family, condition, L, arm = key
    with gzip.open(RESULTS / ("%s-%s-%d-%s.json.gz" % key), "rt") as handle:
        data = json.load(handle)
    out = Counter()
    info = {}
    learner = Learner(arm)
    laws = [r["law"] for r in data["episodes"]]
    lawA = data["episodes"][0]["law"]
    events = [events_of(family, r) for r in data["episodes"]]
    dis = Counter()

    def watch(lr, scene, dials, action):
        t = action[1]
        step, marking = dials[t], scene.targets[t]
        picks = set()
        for ctx in lr.contexts:
            sc = ctx.scores(step, marking)
            if sum(s > 0.1 for s in sc) == 1 and ((step, marking) in ctx.choice or any(
                    k[0] == step for k in ctx.choice)):
                picks.add(max(range(4), key=sc.__getitem__))
        tag = "frozen" if lr.frozen else "learning"
        dis[f"{tag}_decisions"] += 1
        dis[f"{tag}_contexts_disagree"] += len(picks) > 1
        cur = lr.know.scores(step, marking)
        dis[f"{tag}_current_uncertain"] += sum(s > 0.1 for s in cur) > 1

    def run_probes(rows):
        res = []
        for row in rows:
            copy = deepcopy(learner)
            copy.frozen = True
            if arm == "blank":
                copy.contexts, copy.current = [Knowledge()], 0
            best = bfs_shortest(family, row)
            log = drive(copy, family, row, best + 2, watch if arm == "baby" else None)
            out["probe_rows"] += 1
            out["probe_log_differs"] += log != row["log"]
            res.append((row, copy, log))
        return res

    peak, viol_theirs = 0, 0
    before_done = False
    probes_before = [r for r in data["probes"] if r["when"] == "before"]
    for i, row in enumerate(data["episodes"]):
        if probes_before and not before_done and row["law"] != lawA:
            before_done = True
            run_probes(probes_before)
        log = drive(learner, family, row, 60, watch if arm == "baby" else None)
        out["episode_rows"] += 1
        out["episode_log_differs"] += log != row["log"]
        viol_theirs += learner.violations()
        peak = max(peak, resident_bytes(learner))
        if arm != "blank":
            out.update(check_rules(learner, laws, events, i))
    out["violations_theirs"] = viol_theirs
    out["violations_field_differs"] = int(viol_theirs != data["violations"])
    out["peak_field_differs"] = int(peak != data["peak_bytes"])
    info["peak"] = peak
    info["pickle_bytes"] = len(pickle.dumps(learner))
    info["contexts"] = len(learner.contexts)
    out["episode_counter_not_59"] = int(learner.episode != 59)

    # stored checkpoint holds the same knowledge as my independently driven learner
    if arm == "baby":
        stored = pickle.loads((RESULTS / "checkpoints" / ("%s-%s-%d-%s.pkl" % key)).read_bytes())
        same = len(stored.contexts) == len(learner.contexts) and stored.current == learner.current \
            and all(a.choice == b.choice and a.gate == b.gate and a.proof == b.proof
                    and a.gate_proof == b.gate_proof for a, b in zip(stored.contexts, learner.contexts))
        out["checkpoint_knowledge_differs"] = int(not same)
        out["checkpoint_frozen_flag"] = int(stored.frozen)
        out["checkpoint_episode_not_59"] = int(stored.episode != 59)

    end = [r for r in data["probes"] if r["when"] in ("end", "after")]
    done = run_probes(end)
    # order independence: last probe first, on a fresh copy
    if end:
        rev = run_probes(list(reversed(end)))
        out["probe_rows"] -= len(end)
        out["probe_order_dependence"] = sum(a[2] != b[2] for a, b in zip(done, reversed(rev)))

    if arm == "baby" and condition == "stable":
        trained_pairs = {tuple(m) for r in data["episodes"] for m in r["targets"]}
        known_pairs = {k[1] for ctx in learner.contexts for k in ctx.choice} | \
                      {m for ctx in learner.contexts for m in ctx.gate}
        out["knowledge_mentions_untrained_pair"] = len(known_pairs - trained_pairs)
        tr_chain = set()
        for r in data["episodes"]:
            tr_chain.add(frozenset(tuple(r["targets"][j]) for j in needed_targets(r)))
        t2 = Counter()
        for row, copy, log in done:
            adv = [(a[1], None) for a in log if a[-1]]
            # steps: replay
            dials = [0] * len(row["targets"])
            rel = []
            for a in log:
                if a[-1]:
                    t = a[1]
                    rel.append((t, relation(copy.know, dials[t], tuple(row["targets"][t]))))
                    dials[t] += 1
            assert len(rel) == len(copy.sources)
            for (t, r), s in zip(rel, copy.sources):
                assert (r is None and s is None) or (r[0], r[1]) == s
            kind = row["kind"]
            solved = all(dials[g] == 2 for g in row["goals"]) and len(log) <= bfs_shortest(family, row) + 2
            if kind == "layout":
                t2["layout_advances"] += len(rel)
                need = needed_targets(row)
                t2["layout_needed_advance_using_pair_specific_rule"] += sum(
                    1 for t, r in rel if t in need and r is not None and r[0][1] == "pair")
                t2["layout_advance_without_source"] += sum(1 for t, r in rel if r is None)
                continue
            t2["combo"] += 1
            if not solved:
                continue
            t2["combo_success"] += 1
            ids = {r[0]: r for t, r in rel if r is not None}
            v0 = len({r[1] for r in ids.values()}) >= 2
            t2["V0_coded"] += v0
            t2["V0_differs_from_stored_flag"] += v0 != row["two_sources"]
            pos = {r[2] for r in ids.values() if r[2] is not None}
            t2["V1_positive_evidence_only"] += len(pos) >= 2
            by_target = {}
            for t, r in rel:
                if r is not None:
                    by_target.setdefault(t, set()).add(r[1])
            ts = list(by_target.values())
            v2 = any(a != b for i, x in enumerate(ts) for y in ts[i + 1:] for a in x for b in y)
            t2["V2_relations_on_different_targets"] += v2
            v4 = False
            for step in (0, 1):
                eps = {r[1] for r in ids.values() if r[0][0] == step}
                v4 |= len(eps) >= 2
            t2["V4_two_relations_at_same_dial_step"] += v4
            novel = frozenset(tuple(row["targets"][j]) for j in needed_targets(row)) not in tr_chain
            t2["novel_chain"] += novel
            t2["novel_chain_V0"] += novel and v0
            t2["novel_chain_V2"] += novel and v2
            t2["relations_used"] += len(ids)
            t2["pair_specific_relations_used"] += sum(1 for k in ids if k[1] == "pair")
            t2["all_relations_from_one_episode"] += len({r[1] for r in ids.values()}) == 1
            t2["advance_without_source"] += sum(1 for t, r in rel if r is None)
        info["t2"] = dict(t2)
    info["disagree"] = dict(dis)
    info["stats"] = learner.stats
    return key, dict(out), info


if __name__ == "__main__":
    keys = [(f, c, L, a) for f in FAMILIES for c in CONDITIONS for L in FINAL for a in ARMS]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(lifetime, keys, chunksize=4))
    total = {a: Counter() for a in ARMS}
    t2 = Counter()
    dis = {c: Counter() for c in CONDITIONS}
    peak = Counter()
    ctxs = {c: Counter() for c in CONDITIONS}
    stats = Counter()
    for key, out, info in rows:
        total[key[3]].update(out)
        if key[3] == "baby":
            t2.update(info.get("t2", {}))
            dis[key[1]].update(info["disagree"])
            peak["max_resident"] = max(peak["max_resident"], info["peak"])
            peak["max_pickle"] = max(peak["max_pickle"], info["pickle_bytes"])
            ctxs[key[1]][info["contexts"]] += 1
            stats.update(info["stats"])
    stage9 = (HERE.parent.parent / "stage9" / "checkpoints" / "shift-9102-replayed.pkl").stat().st_size
    result = dict(totals={a: dict(v) for a, v in total.items()}, T2=dict(t2),
                  disagreement={c: dict(v) for c, v in dis.items()},
                  peak=dict(peak, stage9_checkpoint_file=stage9,
                            total=peak["max_resident"] + stage9),
                  baby_contexts_at_end={c: dict(v) for c, v in ctxs.items()},
                  baby_stats=dict(stats))
    (HERE / "a2_drive.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))
