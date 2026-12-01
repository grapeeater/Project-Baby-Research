"""Development checks on used worlds, on audit physics, for three learners: Stage XVIII-b
(Verified), Stage XVIII-c (Contextual) and the auditor's sketch (Branching, c_branch.py).

py -3.12 stage18c/audit/c_tests.py failed
        the lifetime that failed P6
py -3.12 stage18c/audit/c_tests.py near <seeds> <workers>
        A, B, C, A, then a D that has A's prerequisites and locks and a choice law made to agree
        with A's on a chosen share of situations (0.25 is an ordinary other world; a real rule
        change keeps 0.50 to 0.78). Counts false established facts, and what she ends up knowing
        about D as established knowledge.
py -3.12 stage18c/audit/c_tests.py back <seeds> <workers>
        a world, its changed rule, another world, then the changed rule again (the implementer's
        return test), with locks: how much of the changed rule survives the absence
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from random import Random

from b_common import HERE, SETS, D, Table, drive, fam, four, key_of, probe_scenes, scene_for
from a18_common import TUP, mem_false

ARMS = ("b", "c", "branch")
SHARES = (0.25, 0.45, 0.6, 0.75)


def make(arm):
    if arm == "b":
        from stage18b.learner import Verified
        return Verified("baby")
    if arm == "c":
        from stage18c.learner import Contextual
        return Contextual("baby")
    from c_branch import Branching
    return Branching("baby")


class Near:
    """A's prerequisites and locks; in a chosen share of situations A's choice, else another one."""
    def __init__(self, a, x, share, tag):
        self.requires, self.locks = a.requires, a.locks
        rng = Random(f"audit18c-near/{tag}")
        self.table = {}
        for s in (0, 1):
            for t in TUP:
                mine = a.right(False, s, t)
                if rng.random() < share:
                    self.table[s, t] = mine
                else:
                    other = x.right(False, s, t)
                    self.table[s, t] = other if other != mine else (mine + 1 + rng.randrange(3)) % 4

    def right(self, changed, step, attrs):
        return self.table[step, tuple(attrs)]


class Changed:
    """A world after its own registered rule change."""
    def __init__(self, a):
        self.requires, self.locks, self.a = a.requires, a.locks, a

    def right(self, changed, step, attrs):
        return self.a.right(True, step, attrs)


def established_alone(lr, rules, scenes):
    """Share of questions solved by a frozen copy holding only established knowledge."""
    from stage18b.learner import fork
    ok = 0
    known = None
    for sc in scenes:
        mine = copy(lr)
        mine.worlds = [fork(m) for m in lr.core]
        mine.searching, mine.confirmed, mine.frozen = None, None, True
        mine.identified = known
        ok += drive(mine, rules, sc, False, 0)["success"]
        known = mine.keep_context()
    return ok / len(scenes)


def as_she_acts(lr, rules, scenes):
    ok = 0
    known = None
    for sc in scenes:
        mine = copy(lr)
        mine.frozen = True
        mine.identified = known
        ok += drive(mine, rules, sc, False, 0)["success"]
        known = mine.keep_context()
    return ok / len(scenes)


def live(lr, plan, seed, tag):
    """plan: [(rules, label, tasks)]. Returns per visit success, false established per task, and
    the learner. A fact is false if no world visited so far accounts for its memory."""
    tables, out, false, seen = [], [], [], []
    for n, (rules, label, count) in enumerate(plan):
        tables.append(Table(rules))
        mine, keys = [], set()
        for i in range(count):
            sc = scene_for(rules, label, seed, f"{tag}{n}", i)
            level = lr.level(sc)
            row = drive(lr, rules, sc, False, 80)
            lr.finish(level, row["solved"], len(sc.targets))
            mine.append(int(row["success"]))
            keys.add(key_of(rules, sc))
            false.append(sum(min(sum(mem_false(t, m)) for t in tables) for m in lr.core))
        out.append(mine)
        seen.append(keys)
    return out, false, seen


def facts(lr):
    return sum(len(m["relations"].yes) + len(m["relations"].no) + len(m["locking"].yes) + len(m["locking"].no)
               + sum(len(c.own) for c in m["contexts"]) for m in lr.core)


def run_failed(arm):
    key, seed = ["q7", "q8", "q9", "q10"], 99006
    worlds, labels, _, _ = four(key, seed)
    lr = make(arm)
    plan = [(worlds[w], labels[w], 120) for w in (0, 1, 2, 0, 3)]
    # the formal lifetime numbers its visits 0..4 with no tag
    succ, false, seen = live(lr, plan, seed, "")
    q = probe_scenes(worlds[3], labels[3] + "/audit", seed, seen[4])
    return dict(arm=arm, success=[sum(s) for s in succ], false_tasks=sum(v > 0 for v in false), most=max(false),
                first=next((i for i, v in enumerate(false) if v), None), memories=len(lr.worlds), facts=facts(lr),
                events={e: lr.events.count(e) for e in set(lr.events)},
                d_alone=established_alone(lr, worlds[3], q), d_acting=as_she_acts(lr, worlds[3], q))


def run_near(task):
    key, seed, share, arm = task
    worlds, labels, _, _ = four(key, seed)
    x = fam(key[3], seed)
    near = Near(worlds[0], x, share, f"{key[0]}/{key[3]}/{seed}/{share}")
    agree = sum(near.table[s, t] == worlds[0].right(False, s, t) for s in (0, 1) for t in TUP) / 128
    lr = make(arm)
    label = f"{key[0]}~{share}"
    plan = [(worlds[0], labels[0], 120), (worlds[1], labels[1], 120), (worlds[2], labels[2], 120), (worlds[0], labels[0], 120),
            (near, label, 120)]
    succ, false, seen = live(lr, plan, seed, "near")
    qd = probe_scenes(near, label + "/audit", seed, seen[4])
    qa = probe_scenes(worlds[0], labels[0] + "/audit", seed, seen[0] | seen[3])
    home_core = lr.core[lr.home] if lr.searching is None else None
    return dict(key=key, seed=seed, share=share, agree=agree, arm=arm, d_success=sum(succ[4]), d_first30=sum(succ[4][:30]),
                false_tasks=sum(v > 0 for v in false), most=max(false), memories=len(lr.worlds), facts=facts(lr),
                events={e: lr.events.count(e) for e in set(lr.events)},
                d_alone=established_alone(lr, near, qd), d_acting=as_she_acts(lr, near, qd),
                a_alone=established_alone(lr, worlds[0], qa), a_acting=as_she_acts(lr, worlds[0], qa))


def run_back(task):
    key, seed, arm = task
    worlds, labels, _, _ = four(key, seed)
    a, b = worlds[0], worlds[1]
    ch = Changed(a)
    lr = make(arm)
    lab = labels[0] + "#"
    plan = [(a, labels[0], 90), (ch, lab, 90), (b, labels[1], 60), (ch, lab, 30)]
    succ, false, seen = live(lr, plan, seed, "back")
    # which tasks need a situation whose rule changed
    aff = []
    for n in (1, 3):
        row = []
        for i in range(plan[n][2]):
            sc = scene_for(ch, lab, seed, f"back{n}", i)
            row.append(any(a.right(False, s, t) != a.right(True, s, t) for t in key_of(ch, sc) for s in (0, 1)))
        aff.append(row)
    # false against either law of A, or B: the changed law is A's own
    return dict(key=key, seed=seed, arm=arm, before=[s for s, f in zip(succ[1], aff[0]) if f][-5:],
                back=[s for s, f in zip(succ[3], aff[1]) if f], back_all=sum(succ[3]),
                false_tasks=sum(v > 0 for v in false), most=max(false), memories=len(lr.worlds), facts=facts(lr),
                events={e: lr.events.count(e) for e in set(lr.events)})


def mean(v):
    v = list(v)
    return sum(v) / len(v) if v else float("nan")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "failed":
        text = "the lifetime that failed P6 (q7+q8+q9+q10, seed 99006), on audit physics\n"
        for arm in ARMS:
            text += json.dumps(run_failed(arm)) + "\n"
        print(text)
        open(HERE / "out_c_failed.txt", "w").write(text)
        sys.exit()
    n, workers = int(sys.argv[2]), int(sys.argv[3])
    seeds = range(990101, 990101 + n)
    if mode == "near":
        work = [(key, seed, share, arm) for key in SETS for seed in seeds for share in SHARES for arm in ARMS]
        fn = run_near
    else:
        work = [(key, seed, arm) for key in SETS for seed in seeds for arm in ARMS]
        fn = run_back
    # each finished run is kept, so an interrupted call resumes (a first near run died silently)
    part = HERE / f"out_c_{mode}.jsonl"
    outs = [json.loads(x) for x in open(part)] if part.exists() else []
    have = {json.dumps([o["key"], o["seed"], o.get("share"), o["arm"]]) for o in outs}
    todo = [t for t in work if json.dumps([t[0], t[1], t[2] if mode == "near" else None, t[-1]]) not in have]
    with ProcessPoolExecutor(max_workers=workers) as pool, open(part, "a") as keep:
        for o in pool.map(fn, todo, chunksize=1):
            outs.append(o)
            keep.write(json.dumps(o) + chr(10))
            keep.flush()
    json.dump(outs, open(HERE / f"out_c_{mode}.json", "w"))
    text = ""
    if mode == "near":
        for share in SHARES:
            for arm in ARMS:
                m = [o for o in outs if o["share"] == share and o["arm"] == arm]
                text += (f"share {share} (actual {mean(o['agree'] for o in m):.2f}) {arm:6s}: n {len(m)} | lifetimes with a false established fact"
                         f" {sum(o['most'] > 0 for o in m)} (most {max(o['most'] for o in m)}) | D success {mean(o['d_success'] for o in m) / 120:.3f}"
                         f" first 30 {mean(o['d_first30'] for o in m) / 30:.3f} | D from established alone {mean(o['d_alone'] for o in m):.3f}"
                         f" as she acts {mean(o['d_acting'] for o in m):.3f} | A alone {mean(o['a_alone'] for o in m):.3f} acts {mean(o['a_acting'] for o in m):.3f}"
                         f" | memories {mean(o['memories'] for o in m):.2f} | branches {sum(o['events'].get('branch', 0) for o in m)}"
                         f" forgot {sum(o['events'].get('forgot', 0) for o in m)}\n")
    else:
        for arm in ARMS:
            m = [o for o in outs if o["arm"] == arm]
            text += (f"{arm:6s}: n {len(m)} | affected tasks: last 5 before leaving {mean(x for o in m for x in o['before']):.3f}"
                     f" | first 5 back {mean(x for o in m for x in o['back'][:5]):.3f} | all affected back {mean(x for o in m for x in o['back']):.3f}"
                     f" | all 30 back {mean(o['back_all'] for o in m) / 30:.3f} | lifetimes with a fact false for both worlds (changed law counted false) {sum(o['most'] > 0 for o in m)}"
                     f" | memories {mean(o['memories'] for o in m):.2f} | branches {sum(o['events'].get('branch', 0) for o in m)}\n")
    print(text)
    open(HERE / f"out_c_{mode}.txt", "w").write(text)
