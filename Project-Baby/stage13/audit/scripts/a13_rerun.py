"""Stage XIII: rerun every learner against own physics; compare logs, tasks, stated confidence,
checkpoints; check every written choice rule and every prerequisite fact after every episode."""
import gzip, json, sys, pickle
from copy import deepcopy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
R = P / "stage13" / "results"


def needed(rules, T, G):
    need, stack = set(G), list(G)
    while stack:
        i = stack.pop()
        for j, o in enumerate(T):
            if j != i and j not in need and rules.requires(T[i], o):
                need.add(j); stack.append(j)
    return need


def drive(learner, rules, scene, changed, limit, check):
    T = scene.targets; dial = [0] * len(T); log = []; bad = 0
    learner.start(scene)
    cap = limit or 2 * len(needed(rules, T, scene.goals)) + 2
    for _ in range(cap):
        before = tuple(dial)
        act = learner.choose(before)
        if act is None: break
        i, c = act
        blocked = any(j != i and dial[j] < 2 and rules.requires(T[i], T[j]) for j in range(len(T)))
        adv = dial[i] < 2 and not blocked and c == rules.right(changed, dial[i], T[i])
        if adv: dial[i] += 1
        learner.observe(before, act, adv)
        log.append([i, c, int(adv)])
        if check:
            bad += sum(not mask >> rules.right(changed, s, a) & 1 for s, a, mask in learner.written)
        if all(dial[g] == 2 for g in scene.goals): break
    return log, bad


def facts_bad(rules, rel):
    from stage12.learner import TUPLES
    def req(p):
        t, u = TUPLES[p // 64], TUPLES[p % 64]; return t != u and rules.requires(t, u)
    return sum(req(p) for p in rel.no) + sum(not req(p) for p in rel.yes) + sum(not any(req(p) for p in g) for g in rel.some)


def check(path):
    from stage12 import study as xii
    from stage12.learner import Learner as Previous, Choices
    from stage13.learner import Learner, Tiered
    from stage13.study import family
    path = Path(path)
    d = json.load(gzip.open(path, "rt"))
    n, c, l, a = d["family"], d["condition"], d["lifetime"], d["arm"]
    rules = family(n, l)
    learner = Previous("baby") if a == "previous" else Learner(a)
    out = dict(log_diff=0, task_diff=0, false_rules=0, false_facts_ever=0, conf_diff=0, probe_diff=0, ckpt_diff=0, n=1)
    seen = set()

    def probes(when):
        rows = [p for p in d["probes"] if p["when"] == when]
        if not rows: return
        learner.relations.tier() if isinstance(learner, Learner) else learner.relations.hypotheses()
        for p in rows:
            copy = deepcopy(learner); copy.frozen = True
            if copy.arm == "blank": copy.relations, copy.contexts, copy.current = Tiered(), [Choices()], 0
            scene = xii.probe_scene(rules, n, l, p["kind"], p["index"], seen)
            if [list(map(list, scene.targets)), list(scene.goals)] != [p["targets"], p["goals"]]: out["task_diff"] += 1
            if isinstance(copy, Learner) and copy.confident(scene) != p["confident"]: out["conf_diff"] += 1
            log, _ = drive(copy, rules, scene, p["changed"], 0, False)
            if log != p["log"]: out["probe_diff"] += 1

    for idx, r in enumerate(d["episodes"]):
        if c == "change" and idx == 90: probes("before")
        scene = xii.training_scene(rules, n, l, idx)
        if [list(map(list, scene.targets)), list(scene.goals)] != [r["targets"], r["goals"]]: out["task_diff"] += 1
        log, bad = drive(learner, rules, scene, r["changed"], 80, True)
        if log != r["log"]: out["log_diff"] += 1
        out["false_rules"] += bad
        out["false_facts_ever"] += facts_bad(rules, learner.relations)
        seen.add(frozenset(scene.targets[i] for i in needed(rules, scene.targets, scene.goals)))
    if a == "baby":
        saved = pickle.loads((R / "checkpoints" / (path.name[:-8] + ".pkl")).read_bytes())
        same = (saved.relations.yes == learner.relations.yes and saved.relations.no == learner.relations.no
                and [x.own for x in saved.contexts] == [x.own for x in learner.contexts] and saved.current == learner.current)
        out["ckpt_diff"] += not same
    probes("end"); probes("after")
    return out


if __name__ == "__main__":
    files = sorted(str(p) for p in R.glob("*.json.gz"))
    if len(sys.argv) > 1: files = [f for f in files if any(k in f for k in sys.argv[1:])]
    tot = {}
    with ProcessPoolExecutor(max_workers=8) as pool:
        for k, o in enumerate(pool.map(check, files, chunksize=1)):
            for key, v in o.items(): tot[key] = tot.get(key, 0) + int(v)
            if k % 100 == 99: print(k + 1, tot, flush=True)
    print("TOTAL", tot)
