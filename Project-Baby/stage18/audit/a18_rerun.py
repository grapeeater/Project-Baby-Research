"""Stage XVIII: rerun the learner on audit physics and compare with the saved record.

For every `new` lifetime: every learning action and every examination answer against the record;
stored facts checked after every task with the audit's own tables, three ways (kept memory as
registered, working notes, and each memory against the world it was mostly used in); wrong-world
actions recomputed; a hash of everything stored taken before and after every examination. The D
curves of the learner new to D and of `truth` are rerun too.

py -3.12 stage18/audit/a18_rerun.py [workers]      writes out_rerun.json, out_rerun.txt
"""
import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import copy, deepcopy

from a18_common import (HERE, ROOT, Table, drive, key_of, mem_false, probe_scenes, scene_for,
                        state_hash, worlds_for)

VISIT = 120


def frozen(lr):
    c = copy(lr)
    c.frozen = True
    return c


def learn(lr, rules, scene):
    level = lr.level(scene)
    row = drive(lr, rules, scene, False, 80)
    lr.finish(level, row["solved"], len(scene.targets))
    return row


def exam(lr, rules, scenes):
    """(persistent share, strict share, logs). Only an index is handed from question to question."""
    from stage18.learner import Persisting
    carried = strict = 0
    logs = dict(carried=[], strict=[])
    known = None
    for sc in scenes:
        r = drive(frozen(lr), rules, sc, False, 0)
        strict += r["success"]
        logs["strict"].append([list(x) for x in r["log"]])
        if isinstance(lr, Persisting):
            mine = frozen(lr)
            mine.identified = known
            r = drive(mine, rules, sc, False, 0)
            known = mine.keep_context()
            if known is not None and not isinstance(known, int):
                raise RuntimeError("more than an index was carried")
        carried += r["success"]
        logs["carried"].append([list(x) for x in r["log"]])
    return carried / len(scenes), strict / len(scenes), logs


def kept_and_working(lr):
    s = lr.searching
    working = list(lr.worlds) + ([s["scratch"], s["left"][1]] if s else [])
    kept = [m for i, m in enumerate(lr.worlds) if s or i != lr.home or lr.confirmed is None]
    if not s and lr.confirmed is not None:
        kept.append(lr.confirmed)
    return kept, working


def d_curve(lr, rules, label, seed):
    seen = set()
    scenes = probe_scenes(rules, label, seed, seen)
    pts, training = [exam(lr, rules, scenes)], []
    for i in range(30):
        sc = scene_for(rules, label, seed, "curve", i)
        training.append([list(x) for x in learn(lr, rules, sc)["log"]])
        pts.append(exam(lr, rules, scenes))
    return dict(curve=[p[0] for p in pts], curve_strict=[p[1] for p in pts],
                curve_logs=[p[2] for p in pts], curve_training=training)


def same_curve(mine, saved):
    return int(mine["curve"] != saved["curve"]) + int(mine["curve_strict"] != saved["curve_strict"]) \
        + int(mine["curve_training"] != [[list(x) for x in t] for t in saved["curve_training"]]) \
        + sum(a[k] != [[list(x) for x in q] for q in b[k]] for a, b in zip(mine["curve_logs"], saved["curve_logs"])
              for k in ("carried", "strict"))


def run(task):
    names, seed = task
    from stage17.learner import Planning
    from stage18.learner import Persisting
    d = json.load(gzip.open(ROOT / "stage18" / "results" / "final-1.json.gz", "rt"))
    worlds, labels = worlds_for(names, seed)
    rec = {r["arm"]: r for r in d["rows"] if r["sets"] == labels and r["seed"] == seed}
    del d
    tables = [Table(r) for r in worlds]
    out = dict(task=[list(names), seed], diff=0, mutated=0)
    # ---- the learner new to D, and truth ------------------------------------------------
    out["diff_wiped_curve"] = same_curve(d_curve(Persisting("baby"), worlds[3], labels[3], seed), rec["wiped"]["visits"][4])
    t = Planning("baby")
    t.relations.yes, t.locking.yes = set(tables[3].req), set(tables[3].lock)
    t.relations.no = {p for p in range(4096) if p % 65 and p not in tables[3].req}
    t.locking.no = {p for p in range(4096) if p % 65 and p not in tables[3].lock}
    out["diff_truth_curve"] = same_curve(d_curve(t, worlds[3], labels[3], seed), rec["truth"])
    # ---- her lifetime ---------------------------------------------------------------------
    lr = Persisting("baby")
    saved = rec["new"]["visits"]
    seen = [set() for _ in worlds]
    probes_a = None
    used_by = {}                 # memory index -> {world: tasks acted from it}
    wrong_reg = acts_reg = 0
    owner = {}
    kept_reg, work_reg, kept_strict, parts = [], [], [], [0, 0, 0]
    visits = []
    for v, w in enumerate((0, 1, 2, 0, 3)):
        rules, label = worlds[w], labels[w]
        visited = [tables[i] for i in sorted(set((0, 1, 2, 0, 3)[:v + 1]))]
        entry = dict(events_before=len(lr.events))

        def examine(key, where):
            before = state_hash(lr)
            a, b, logs = exam(lr, where, probes_a)
            out["mutated"] += state_hash(lr) != before
            out["diff"] += (a != saved[v][key]) + (b != saved[v][key + "_strict"]) \
                + sum(logs[k] != [[list(x) for x in q] for q in saved[v][key + "_logs"][k]] for k in logs)
            entry[key] = a

        if v == 3:
            examine("probes_before", rules)
        if v == 4:
            before = state_hash(lr)
            out["diff"] += same_curve(d_curve(deepcopy(lr), worlds[3], labels[3], seed), saved[4])
            out["mutated"] += state_hash(lr) != before
        stayed = {}
        misfiled = []
        for i in range(VISIT):
            sc = scene_for(rules, label, seed, v, i)
            row = learn(lr, rules, sc)
            seen[w].add(key_of(rules, sc))
            out["diff"] += [list(x) for x in row["log"]] != [list(x) for x in saved[v]["logs"][i]]
            used = lr.acting
            if used is not None:
                if i >= 5:
                    wrong_reg += len(row["log"]) * (owner.get(used, w) != w)
                stayed[used] = stayed.get(used, 0) + 1
                used_by.setdefault(used, {}).setdefault(w, 0)
                used_by[used][w] += 1
            if i >= 5:
                acts_reg += len(row["log"])
            kept, working = kept_and_working(lr)
            k = sum(min(sum(mem_false(t, m)) for t in visited) for m in kept)
            wk = sum(min(sum(mem_false(t, m)) for t in visited) for m in working)
            kept_reg.append(k)
            work_reg.append(wk)
            misfiled.append(wk)
            out["diff"] += (k != saved[v]["false_kept_trace"][i]) + (wk != saved[v]["false_working_trace"][i])
        for used, n in stayed.items():
            if used not in owner and n > VISIT / 2:
                owner[used] = w
        # stricter than the registered row: each stored memory against the world that owns it
        strict = 0
        for i, m in enumerate(lr.worlds):
            if i in owner:
                f = mem_false(tables[owner[i]], m)
                strict += sum(f)
                for j in range(3):
                    parts[j] += f[j]
        kept_strict.append(strict)
        entry.update(memories=len(lr.worlds), home=lr.home, searching=bool(lr.searching),
                     events=lr.events[entry.pop("events_before"):], misfiled_tasks=sum(x > 0 for x in misfiled),
                     success_first=row and None)
        if v == 0:
            probes_a = probe_scenes(rules, label, seed, seen[0])
            examine("probes_after", rules)
        if v == 2:
            examine("a_probes", worlds[0])
        visits.append(entry)
    out.update(kept_registered_max=max(kept_reg), working_max=max(work_reg), working_at_visit_end=[work_reg[119 + 120 * i] for i in range(5)],
               kept_by_owner_at_visit_end=kept_strict, wrong_actions=wrong_reg, actions=acts_reg, owner={str(k): v for k, v in owner.items()},
               used_by={str(k): v for k, v in used_by.items()}, visits=visits,
               wrong_saved=sum(x["wrong_actions"] for x in saved), actions_saved=sum(x["actions"] for x in saved))
    return out


def main():
    d = json.load(gzip.open(ROOT / "stage18" / "results" / "final-1.json.gz", "rt"))
    work = sorted({(tuple(r["sets"][:3]) + (r["sets"][3].split("+")[1],), r["seed"]) for r in d["rows"]})
    del d
    if "--one" in sys.argv:
        work = work[:1]
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 6
    outs = []
    with ProcessPoolExecutor(max_workers=n) as pool:
        for o in pool.map(run, work, chunksize=1):
            outs.append(o)
            print(len(outs), o["task"], "diff", o["diff"], o["diff_wiped_curve"], o["diff_truth_curve"], "mutated", o["mutated"],
                  "kept", o["kept_registered_max"], "working", o["working_max"], flush=True)
    json.dump(outs, open(HERE / ("out_rerun_one.json" if "--one" in sys.argv else "out_rerun.json"), "w"))
    tot = {k: sum(o[k] for o in outs) for k in ("diff", "diff_wiped_curve", "diff_truth_curve", "mutated", "kept_registered_max",
                                                 "wrong_actions", "actions", "wrong_saved", "actions_saved")}
    text = f"lifetimes {len(outs)} {tot}\n" \
           f"kept memory against its owning world at each visit's end, summed: {[sum(o['kept_by_owner_at_visit_end'][i] for o in outs) for i in range(5)]}\n" \
           f"working notes with false facts at each visit's end, summed: {[sum(o['working_at_visit_end'][i] for o in outs) for i in range(5)]}\n" \
           f"largest in working notes: {max(o['working_max'] for o in outs)}\n"
    print(text)
    if "--one" not in sys.argv:
        open(HERE / "out_rerun.txt", "w").write(text)


if __name__ == "__main__":
    main()
