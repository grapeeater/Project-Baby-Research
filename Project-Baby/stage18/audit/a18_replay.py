"""Learner-free check of the saved Stage XVIII record: every logged action through audit physics,
every examination share, every registered row and the P3 calculation recomputed with the audit's
own arithmetic, and the stored facts at the end of each lifetime against the audit's own tables.

py -3.12 stage18/audit/a18_replay.py        writes out_replay.txt
"""
import gzip
import json

import numpy as np

from a18_common import HERE, ROOT, Table, false_parts, key_of, play, probe_scenes, scene_for, worlds_for


def main():
    d = json.load(gzip.open(ROOT / "stage18" / "results" / "final-1.json.gz", "rt"))
    S = d["summary"]
    wrong = tasks = questions = invalid = 0
    final_false = {}
    per = {}
    for row in d["rows"]:
        names = tuple(row["sets"][:3]) + (row["sets"][3].split("+")[1],)
        seed, arm = row["seed"], row["arm"]
        worlds, labels = worlds_for(names, seed)

        def exam(rules, scenes, share, logs):
            nonlocal wrong, questions
            ok = 0
            for sc, lg in zip(scenes, logs):
                r, s = play(rules, sc, lg)
                wrong += not r
                ok += s
                questions += 1
            wrong += len(scenes) != len(logs) or abs(ok / len(scenes) - share) > 1e-9
            return ok / len(scenes)

        def curve(entry):
            nonlocal wrong, tasks
            scenes = probe_scenes(worlds[3], labels[3], seed, set())
            for k in range(31):
                exam(worlds[3], scenes, entry["curve"][k], entry["curve_logs"][k]["carried"])
                exam(worlds[3], scenes, entry["curve_strict"][k], entry["curve_logs"][k]["strict"])
            for i, lg in enumerate(entry["curve_training"]):
                wrong += not play(worlds[3], scene_for(worlds[3], labels[3], seed, "curve", i), lg)[0]
                tasks += 1
            return len(scenes)

        me = per[tuple(row["sets"]), seed, arm] = {}
        if arm == "truth":
            me["n_d"] = curve(row)
            me["curve"], me["strict"] = row["curve"], row["curve_strict"]
            continue
        seen_a, probes_a = set(), None
        for v, entry in enumerate(row["visits"]):
            w = entry["world"]
            if w != (0, 1, 2, 0, 3)[v]:
                invalid += 1
            rules, label = worlds[w], labels[w]
            if v == 3:
                me["before"] = exam(rules, probes_a, entry["probes_before"], entry["probes_before_logs"]["carried"])
                me["before_strict"] = exam(rules, probes_a, entry["probes_before_strict"], entry["probes_before_logs"]["strict"])
            if v == 4:
                me["n_d"] = curve(entry)
                me["curve"], me["strict"] = entry["curve"], entry["curve_strict"]
            succ = []
            for i, lg in enumerate(entry["logs"]):
                sc = scene_for(rules, label, seed, v, i)
                r, s = play(rules, sc, lg)
                wrong += not r or s != entry["success"][i]
                succ.append(s)
                tasks += 1
                if v == 0:
                    seen_a.add(key_of(rules, sc))
            me[f"succ{v}"] = succ
            if v == 0:
                probes_a = probe_scenes(rules, label, seed, seen_a)
                # the questions are unseen: none repeats a needed set met while learning A
                invalid += sum(key_of(rules, sc) in seen_a for sc in probes_a) + (len(probes_a) != 20)
                me["left"] = exam(worlds[0], probes_a, entry["probes_after"], entry["probes_after_logs"]["carried"])
                me["left_strict"] = exam(worlds[0], probes_a, entry["probes_after_strict"], entry["probes_after_logs"]["strict"])
            if v == 2:
                me["after_bc"] = exam(worlds[0], probes_a, entry["a_probes"], entry["a_probes_logs"]["carried"])
                me["after_bc_strict"] = exam(worlds[0], probes_a, entry["a_probes_strict"], entry["a_probes_logs"]["strict"])
        tables = [Table(r) for r in worlds]
        bad = 0
        for m in row["final"]["working"]:
            ch = [tuple(x) for c in m["choices"] for x in c]
            bad += min(sum(false_parts(t, m["relations"]["yes"], m["relations"]["no"], m["relations"]["some"],
                                       m["locking"]["yes"], m["locking"]["no"], m["locking"]["some"], ch)) for t in tables)
        final_false[arm] = final_false.get(arm, 0) + bad
    out = []
    out.append(f"learner-free replay on audit physics: {tasks} learning tasks, {questions} questions, {wrong} disagreements, {invalid} invalid")
    out.append(f"false facts in memories at the end of lifetimes, by arm (no single world accounts for them): {final_false}")

    def m(v):
        v = list(v)
        return sum(v) / len(v)
    for arm in ("new", "previous", "wiped"):
        mine = [x for k, x in per.items() if k[2] == arm]
        out.append(f"{arm}: n {len(mine)} | left A {m(x['left'] for x in mine):.4f} | on return {m(x['before'] for x in mine):.4f}"
                   f" strict {m(x['before_strict'] for x in mine):.4f} | after B,C {m(x['after_bc'] for x in mine):.4f}"
                   f" strict {m(x['after_bc_strict'] for x in mine):.4f} | first 10 back {m(s for x in mine for s in x['succ3'][:10]):.4f}"
                   f" first task back {m(x['succ3'][0] for x in mine):.4f} | late per visit "
                   + " ".join(f"{m(s for x in mine for s in x[f'succ{v}'][-30:]):.3f}" for v in range(5)))
    keys = sorted(k[:2] for k in per if k[2] == "new")
    T = {a: np.array([per[k + (a,)]["curve"] for k in keys]) for a in ("new", "wiped", "truth")}
    Ts = {a: np.array([per[k + (a,)]["strict"] for k in keys]) for a in ("new", "wiped", "truth")}

    def count(t):
        c = t.mean(0)
        return next((k for k, v in enumerate(c) if v >= 0.9 - 1e-9), t.shape[1])
    for name, tb in (("persistent", T), ("strict", Ts)):
        n = {a: count(t) for a, t in tb.items()}
        rng = np.random.default_rng(80_000)
        mine, tr = [], []
        for _ in range(10_000):
            pk = rng.integers(0, len(keys), len(keys))
            base = count(tb["wiped"][pk])
            mine.append(1 - count(tb["new"][pk]) / max(1, base))
            tr.append(1 - count(tb["truth"][pk]) / max(1, base))
        lowm, lowt = float(np.percentile(mine, 2.5)), float(np.percentile(tr, 2.5))
        ok = (n["wiped"] < 31 and n["truth"] < 31 and n["wiped"] > n["truth"] and n["new"] < 31
              and 5 * (n["wiped"] - n["new"]) >= 4 * (n["wiped"] - n["truth"]) and lowm > 0)
        out.append(f"P3 {name}: tasks to 90% her {n['new']} truth {n['truth']} new learner {n['wiped']} | her saving lower bound {lowm:.4f}"
                   f" truth's {lowt:.4f} | share of resamples with her saving <= 0: {np.mean(np.array(mine) <= 0):.4f} | passes as registered: {ok}")
        # other generators: is the verdict a property of seed 80000?
        lows = []
        for s in range(20):
            rng = np.random.default_rng(1000 + s)
            mm = []
            for _ in range(10_000):
                pk = rng.integers(0, len(keys), len(keys))
                mm.append(1 - count(tb["new"][pk]) / max(1, count(tb["wiped"][pk])))
            lows.append(float(np.percentile(mm, 2.5)))
        out.append(f"   lower bound under 20 other generator seeds: min {min(lows):.4f} max {max(lows):.4f}, above zero in {sum(x > 0 for x in lows)}")
    out.append("saved summary: " + json.dumps({k: S["transfer"][k] for k in ("tasks", "tasks_truth", "tasks_new_learner", "saved_low", "truth_saved_low")})
               + " | new " + json.dumps({k: S["new"][k] for k in ("left_a", "back_in_a", "a_after_b_c", "return_first_10")}))
    out.append(f"D questions per lifetime: {sorted({x['n_d'] for x in per.values()})}")
    np.save(HERE / "out_curves.npy", np.stack([T["new"], T["wiped"], T["truth"], Ts["new"], Ts["wiped"], Ts["truth"]]))
    json.dump([list(k) for k in keys], open(HERE / "out_curve_keys.json", "w"))
    text = "\n".join(out)
    print(text)
    open(HERE / "out_replay.txt", "w").write(text + "\n")


if __name__ == "__main__":
    main()
