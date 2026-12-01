"""Learner-free check of the saved Stage XVIII-b record with the audit's own physics, truth tables,
transfer and twin worlds and arithmetic: every logged action, every examination share, the false
established facts task by task, and every row.

py -3.12 stage18c/audit/b_replay.py        writes out_b_replay.txt and out_b_replay.json
"""
import gzip
import json

from b_common import HERE, ROOT, Table, fact_false, four, key_of, play, probe_scenes, scene_for, schedule, walk

T975 = {8: 2.306004, 7: 2.364624}   # Student t, 97.5th percentile


def mean(v):
    v = list(v)
    return sum(v) / len(v)


class Check:
    def __init__(self):
        self.tasks = self.questions = self.wrong = self.invalid = 0

    def exam(self, rules, scenes, share, logs):
        ok = 0
        for sc, lg in zip(scenes, logs):
            r, s = play(rules, sc, lg)
            self.wrong += not r
            ok += s
            self.questions += 1
        self.wrong += len(scenes) != len(logs) or abs(ok / len(scenes) - share) > 1e-9
        return ok / len(scenes)

    def both(self, rules, scenes, entry, key):
        a = self.exam(rules, scenes, entry[key], entry[key + "_logs"]["carried"])
        b = self.exam(rules, scenes, entry[key + "_strict"], entry[key + "_logs"]["strict"])
        return a, b

    def train(self, rules, label, seed, phase, entry, seen=None):
        for i, lg in enumerate(entry["logs"]):
            sc = scene_for(rules, label, seed, phase, i)
            r, s = play(rules, sc, lg)
            self.wrong += not r or s != entry["success"][i]
            self.tasks += 1
            if seen is not None:
                seen.add(key_of(rules, sc))

    def curve(self, entry, rules, label, seed):
        scenes = probe_scenes(rules, label, seed, set())
        for k in range(len(entry["curve"])):
            self.exam(rules, scenes, entry["curve"][k], entry["curve_logs"][k]["carried"])
            self.exam(rules, scenes, entry["curve_strict"][k], entry["curve_logs"][k]["strict"])
        for i, lg in enumerate(entry["curve_training"]):
            self.wrong += not play(rules, scene_for(rules, label, seed, "curve", i), lg)[0]
            self.tasks += 1
        return mean(entry["curve"][1:31]), mean(entry["curve_strict"][1:31])

    def core(self, entry, worlds, asked, out, number):
        for v, exam in entry.get("core_exams", {}).items():
            a = self.exam(worlds[int(v)], asked[int(v)], exam["share"], exam["logs"]["carried"])
            self.exam(worlds[int(v)], asked[int(v)], exam["strict"], exam["logs"]["strict"])
            out[f"{number}/{v}"] = a


def false_trace(row, worlds):
    """Per task: false established facts (no visited world accounts for the memory), and facts."""
    tables, visited, out, facts = {}, [], [], []
    stream = walk([c for v in row["visits"] for c in v["established"]])
    for visit in row["visits"]:
        w = visit["world"]
        if w not in visited:
            visited.append(w)
            tables[w] = Table(worlds[w])
        for _ in visit["logs"]:
            now = next(stream)
            total = 0
            for held in now.values():
                total += min(sum(fact_false(tables[x], f) for f in held) for x in visited)
            out.append(total)
            facts.append(sum(map(len, now.values())))
    return out, facts


def wrong_world(row):
    owner, wrong, total = {}, 0, 0
    for visit in row["visits"]:
        w = visit["world"]
        for i, lg in enumerate(visit["logs"]):
            used = visit["acted"][i]
            if i >= 5:
                total += len(lg)
                if used is not None and owner.get(used, w) != w:
                    wrong += len(lg)
        for used in set(visit["acted"]) - {None}:
            if used not in owner and visit["acted"].count(used) > len(visit["logs"]) / 2:
                owner[used] = w
    return wrong, total


def tint(v):
    k = len(v)
    m = mean(v)
    sd = (sum((x - m) ** 2 for x in v) / (k - 1)) ** 0.5
    h = T975[k - 1] * sd / k ** 0.5
    return m, m - h, m + h


def main():
    d = json.load(gzip.open(ROOT / "stage18b" / "results" / "record.json.gz", "rt"))
    saved = json.load(open(ROOT / "stage18b" / "results" / "summary.json"))
    ck = Check()
    life, sw = {}, {}
    for row in d["rows"]:
        key, seed, arm = row["key"], row["seed"], row["arm"]
        worlds, labels, _, _ = four(key, seed)
        me = life[tuple(key), seed, arm] = {}
        if arm == "truth":
            me["d"], me["d_strict"] = ck.curve(row, worlds[3], labels[3], seed)
            continue
        probes_a = seen_a = None
        asked, me["core"] = {}, {}
        for n, entry in enumerate(row["visits"]):
            w = entry["world"]
            ck.invalid += w != (0, 1, 2, 0, 3)[n]
            rules, label = worlds[w], labels[w]
            if n == 3:
                me["back"], me["back_strict"] = ck.both(rules, probes_a, entry, "probes_before")
            if n == 4:
                me["d"], me["d_strict"] = ck.curve(entry, rules, label, seed)
            seen = set()
            ck.train(rules, label, seed, n, entry, seen)
            me[f"succ{n}"] = entry["success"]
            if arm == "new" and n < 3:
                asked[w] = probe_scenes(rules, label + "/core", seed, seen)
                ck.invalid += len(asked[w]) != 20 or any(key_of(rules, s) in seen for s in asked[w])
                ck.core(entry, worlds, asked, me["core"], n)
            if n == 0:
                seen_a = seen
                probes_a = probe_scenes(rules, label, seed, seen_a)
                ck.invalid += len(probes_a) != 20
                me["left"], me["left_strict"] = ck.both(rules, probes_a, entry, "probes_after")
                if arm == "new":
                    own = probe_scenes(rules, label + "/own", seed, seen_a)
                    me["own_after"] = ck.exam(rules, own, entry["own_after"], entry["own_after_logs"])
                    me["own_differs_from_p1_questions"] = sum(a.targets != b.targets or a.goals != b.goals for a, b in zip(own, probes_a))
                    me["own_logs_equal_p1_logs"] = entry["own_after_logs"] == entry["probes_after_logs"]["carried"]
            if n == 2:
                me["after_bc"], _ = ck.both(worlds[0], probes_a, entry, "a_probes")
                if arm == "new":
                    me["own_later"] = ck.exam(worlds[0], own, entry["own_later"], entry["own_later_logs"])
        if arm == "new":
            me["false"], me["facts"] = false_trace(row, worlds)
            me["wrong"], me["actions"] = wrong_world(row)
            me["acted_a_in_d"] = row["visits"][4]["acted"].count(row["visits"][0]["acted"][-1])
            me["memories"] = row["visits"][4]["memories"]
            me["bytes"] = row["bytes"]
    for row in d["switched"]:
        key, seed, kind = row["key"], row["seed"], row["kind"]
        _, _, worlds, labels = four(key, seed)
        me = sw[tuple(key), seed, kind] = dict(exams={}, core={}, success=[])
        seen = [set() for _ in worlds]
        probes, asked = {}, {}
        plan = schedule(kind)
        ck.invalid += len(plan) != len(row["visits"])
        for n, entry in enumerate(row["visits"]):
            w = entry["world"]
            ck.invalid += w != plan[n][0] or len(entry["logs"]) != plan[n][1]
            ck.train(worlds[w], labels[w], seed, f"{kind}{n}", entry, seen[w])
            me["success"] += entry["success"]
            if w not in probes:
                probes[w] = probe_scenes(worlds[w], labels[w], seed, seen[w])
                asked[w] = probe_scenes(worlds[w], labels[w] + "/core", seed, seen[w])
            for v, exam in entry.get("exams", {}).items():
                me["exams"][f"{n}/{v}"] = ck.exam(worlds[int(v)], probes[int(v)], exam["share"], exam["logs"]["carried"])
                ck.exam(worlds[int(v)], probes[int(v)], exam["strict"], exam["logs"]["strict"])
            ck.core(entry, worlds, asked, me["core"], n)
        me["false"], me["facts"] = false_trace(row, worlds)
        me["bytes"] = row["bytes"]

    out = [f"learner-free replay on audit physics: {ck.tasks} learning tasks, {ck.questions} questions, {ck.wrong} disagreements, {ck.invalid} invalid"]
    new = {k[:2]: v for k, v in life.items() if k[2] == "new"}
    prev = {k[:2]: v for k, v in life.items() if k[2] == "previous"}
    wiped = {k[:2]: v for k, v in life.items() if k[2] == "wiped"}
    truth = {k[:2]: v for k, v in life.items() if k[2] == "truth"}
    F = saved["figures"]
    for name, arm in (("new", new), ("previous", prev)):
        out.append(f"{name}: n {len(arm)} | left A {mean(x['left'] for x in arm.values()):.4f} | on return {mean(x['back'] for x in arm.values()):.4f}"
                   f" strict {mean(x['back_strict'] for x in arm.values()):.4f} | after B,C {mean(x['after_bc'] for x in arm.values()):.4f}"
                   f" | first 10 back {mean(s for x in arm.values() for s in x['succ3'][:10]):.4f}"
                   f" | task success {mean(s for x in arm.values() for n in range(5) for s in x[f'succ{n}']):.4f}")
    out.append(f"P4: own memory after A {mean(x['own_after'] for x in new.values()):.4f}, after B and C {mean(x['own_later'] for x in new.values()):.4f};"
               f" lifetimes below 100% later: {sum(x['own_later'] < 1 for x in new.values())};"
               f" P4 questions that differ from P1's, per lifetime (of 20): min {min(x['own_differs_from_p1_questions'] for x in new.values())};"
               f" lifetimes where the P4 answers equal P1's action for action: {sum(x['own_logs_equal_p1_logs'] for x in new.values())}")
    wrong, total = sum(x["wrong"] for x in new.values()), sum(x["actions"] for x in new.values())
    out.append(f"P5: {wrong} of {total} = {wrong / total:.4%} (saved {F['wrong_world']:.4%})")
    bad = {k: max(v["false"]) for k, v in new.items() if max(v["false"])}
    out.append(f"P6: lifetimes with a false established fact {len(bad)} of {len(new)}: {bad};"
               f" tasks with one {sum(sum(x > 0 for x in v['false']) for v in new.values())}; established facts at end, mean {mean(v['facts'][-1] for v in new.values()):.0f}")
    core = {}
    for v in new.values():
        for k, s in v["core"].items():
            core.setdefault(k, []).append(s)
    out.append("P6 established alone, pooled (visit/world): " + ", ".join(f"{k} {mean(v):.4f}" for k, v in sorted(core.items()))
               + f" | lifetimes with any under 90%: {sum(any(s < 0.9 - 1e-9 for s in v['core'].values()) for v in new.values())}")
    out.append(f"P7 (recorded only): largest {max([v['bytes'] for v in new.values()] + [v['bytes'] for v in sw.values()]):,}")
    # P3 with the D world as unit
    for name, key in (("persistent", "d"), ("strict", "d_strict")):
        dw = sorted({k[0] for k in new})
        her = [mean(new[k][key] - wiped[k][key] for k in new if k[0] == w) for w in dw]
        top = [mean(truth[k][key] - wiped[k][key] for k in new if k[0] == w) for w in dw]
        prv = [mean(prev[k][key] - wiped[k][key] for k in new if k[0] == w) for w in dw]
        h, t, p = tint(her), tint(top), tint(prv)
        ok = len(dw) >= 8 and t[1] > 0 and h[1] > 0 and 5 * h[0] >= 4 * t[0]
        out.append(f"P3 {name}: D worlds {len(dw)} | her {h[0]:.4f} [{h[1]:.4f}, {h[2]:.4f}] | ceiling {t[0]:.4f} [{t[1]:.4f}, {t[2]:.4f}] | ratio {h[0] / t[0]:.4f}"
                   f" | Stage XVIII learner {p[0]:.4f} | passes {ok}")
        if key == "d":
            out.append("   per D world her/ceiling: " + ", ".join(f"{w[0]}+{w[3]} {a:.3f}/{b:.3f}" for w, a, b in zip(dw, her, top)))
            loo = []
            for i in range(len(dw)):
                hh = tint(her[:i] + her[i + 1:])
                tt = tint(top[:i] + top[i + 1:])
                loo.append((hh[1] > 0 and tt[1] > 0 and 5 * hh[0] >= 4 * tt[0], round(hh[0] / tt[0], 3)))
            out.append(f"   one D world left out (8 left): passes in {sum(a for a, _ in loo)} of {len(loo)}; ratios {[b for _, b in loo]}")
            pair = [new[k][key] - wiped[k][key] for k in sorted(new)]
            out.append(f"   lifetimes ahead of the new learner {sum(x > 0 for x in pair)}, behind {sum(x < 0 for x in pair)}, level {sum(x == 0 for x in pair)}")
    for kind in ("protect", "twin", "cycle12", "cycle6"):
        mine = {k: v for k, v in sw.items() if k[2] == kind}
        bad = {f"{'+'.join(k[0])}/{k[1]}": max(v["false"]) for k, v in mine.items() if max(v["false"])}
        ex, co = {}, {}
        for v in mine.values():
            for k, s in v["exams"].items():
                ex.setdefault(k, []).append(s)
            for k, s in v["core"].items():
                co.setdefault(k, []).append(s)
        out.append(f"{kind}: n {len(mine)} | false established in {len(bad)}: {bad} | success {mean(s for v in mine.values() for s in v['success']):.4f}"
                   f" | established facts at end {mean(v['facts'][-1] for v in mine.values()):.0f}")
        out.append("   as she acts: " + ", ".join(f"{k} {mean(v):.3f}" for k, v in sorted(ex.items())) + " | established alone: "
                   + ", ".join(f"{k} {mean(v):.3f}" for k, v in sorted(co.items())))
    text = "\n".join(out)
    print(text)
    open(HERE / "out_b_replay.txt", "w").write(text + "\n")
    json.dump(dict(life=[[list(k[0]), k[1], k[2], {a: b for a, b in v.items() if not a.startswith("succ") or True}] for k, v in life.items()],
                   switched=[[list(k[0]), k[1], k[2], v] for k, v in sw.items()]), open(HERE / "out_b_replay.json", "w"))


if __name__ == "__main__":
    main()
