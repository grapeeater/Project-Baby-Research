"""Stage XIV: rerun every learner against own physics; compare logs, tasks, stated confidence, checkpoints;
check every written choice rule and every prerequisite fact after every episode; count how often an
unproven belief is obeyed or challenged while learning; count wrong beliefs at the end."""
import gzip, json, sys, pickle
from copy import deepcopy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P)); sys.path.insert(0, str(Path(__file__).parent))
R = P / "stage14" / "results"
from a13_rerun import needed, drive, facts_bad
from stage12.learner import ANY, TOP, pair_id, TUPLES
from stage14.learner import Testing

KEYS = ("obey_refuted_true", "obey_refuted_false", "obey_unknown_true", "obey_unknown_false", "challenge_true", "challenge_false", "weak_true", "weak_false")


class Spy(Testing):
    """Same decisions as Testing (checked: logs must match the record), with counters."""
    rules = None
    def _resolve(self, dials, done, i, path):
        if dials[i] == TOP or i in path: return None
        failed = self.tried.get((i, dials[i], done), 0)
        if dials[i] > 0: return i if failed != ANY else None
        targets = self.scene.targets
        others = sorted((j for j in range(len(dials)) if j != i and dials[j] < TOP), key=lambda j: -self._needs(i, j))
        skipped = []
        for j in others:
            p = self._needs(i, j)
            if self.frozen: follow = p > 0.5; why = None
            else:
                proven = pair_id(targets[i], targets[j]) in self.relations.yes
                worth = self._worth_testing(i, dials)
                follow = proven or (p > 0.5 and (self.refuted or not worth))
                why = None if proven or not follow else ("obey_refuted" if self.refuted else "obey_unknown")
                if not proven and p > 0.5 and not follow: skipped.append(j)
            weak = not follow and ((failed and p > 0.25) or (failed == ANY and p > 0))
            if follow or weak:
                found = self._resolve(dials, done, j, path | {i})
                if found is not None:
                    if not self.frozen and Spy.rules is not None:
                        truth = "true" if Spy.rules.requires(targets[i], targets[j]) else "false"
                        if why: self.count[why + "_" + truth] = self.count.get(why + "_" + truth, 0) + 1
                        elif weak and pair_id(targets[i], targets[j]) not in self.relations.yes: self.count["weak_" + truth] = self.count.get("weak_" + truth, 0) + 1
                    return found
        if failed != ANY:
            if not self.frozen and Spy.rules is not None:
                for j in skipped:
                    truth = "true" if Spy.rules.requires(targets[i], targets[j]) else "false"
                    self.count["challenge_" + truth] = self.count.get("challenge_" + truth, 0) + 1
            return i
        return None


def beliefs(rules, rel):
    fp = miss = 0
    for t in TUPLES:
        for u in TUPLES:
            if t == u: continue
            b = rel.probability(t, u) > 0.5; r = rules.requires(t, u)
            fp += b and not r; miss += r and not b
    return fp, miss


def check(path):
    from stage12 import study as xii
    from stage12.learner import Learner as Previous, Choices
    from stage13.learner import Learner as Unchanged, Tiered
    from stage14.study import family
    path = Path(path)
    d = json.load(gzip.open(path, "rt"))
    n, c, l, a = d["family"], d["condition"], d["lifetime"], d["arm"]
    rules = family(n, l); Spy.rules = rules
    learner = Previous("baby") if a == "previous" else Unchanged("baby") if a == "unchanged" else Spy(a)
    if isinstance(learner, Spy): learner.count = {}
    out = dict(log_diff=0, task_diff=0, false_rules=0, false_facts_ever=0, conf_diff=0, probe_diff=0, ckpt_diff=0, n=1)
    seen = set()

    def probes(when):
        rows = [p for p in d["probes"] if p["when"] == when]
        if not rows: return
        learner.relations.tier() if isinstance(learner, Unchanged) else learner.relations.hypotheses()
        for p in rows:
            copy = deepcopy(learner); copy.frozen = True
            if copy.arm == "blank": copy.relations, copy.contexts, copy.current = Tiered(), [Choices()], 0
            scene = xii.probe_scene(rules, n, l, p["kind"], p["index"], seen)
            if [list(map(list, scene.targets)), list(scene.goals)] != [p["targets"], p["goals"]]: out["task_diff"] += 1
            conf = copy.confident(scene) if isinstance(copy, Unchanged) else None
            if conf != p["confident"]: out["conf_diff"] += 1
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
    extra = dict(key=(n, c, l, a), count=dict(getattr(learner, "count", {})), proven=len(learner.relations.yes))
    if a != "blank":
        learner.relations.tier() if isinstance(learner, Unchanged) else learner.relations.hypotheses()
        extra["beliefs"] = beliefs(rules, learner.relations)
    return out, extra


if __name__ == "__main__":
    files = sorted(str(p) for p in R.glob("*.json.gz"))
    if len(sys.argv) > 1: files = [f for f in files if any(k in f for k in sys.argv[1:])]
    tot = {}; extras = []
    with ProcessPoolExecutor(max_workers=7) as pool:
        for k, (o, e) in enumerate(pool.map(check, files, chunksize=1)):
            extras.append(e)
            for key, v in o.items(): tot[key] = tot.get(key, 0) + int(v)
            if k % 100 == 99: print(k + 1, tot, flush=True)
    print("TOTAL", tot)
    pickle.dump(extras, open(Path(__file__).with_name("a14_extras.pkl"), "wb"))
