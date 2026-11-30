"""Stage XVIII-b rows, from a saved record and the worlds' rules. No learner is used here, so the
replay recomputes them by running this again. (Memory size, P7, and rerun equality, P8, need the
learner: `study.py verify` re-measures them.)

A stored fact is false if no world she has visited accounts for it, memory by memory.
"established" counts facts in the established part of memories; "supposed" counts facts she acts
on that are not established (incorrect assumptions), reported with what they led to.
"""
from stage11.env import TOP
from stage17.world import Episode, needed, shortest
from stage18.run import SETTLING, probe_scenes, scene_for
from stage18b.facts import Truth, is_false, unpack
from stage18b.run import schedule

# two-sided 95% points of Student's t, by degrees of freedom
T95 = {7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145,
       15: 2.131}
WORLDS_NEEDED = 8
TWIN_IN = 16       # P10: false established knowledge in at most 1 lifetime in 16


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else None


def play(rules, scene, log):
    """(every outcome as logged, success)."""
    episode = Episode(rules, scene)
    right = True
    for target, choice, advanced in log:
        right &= int(episode.step((target, choice))[0]) == advanced
    return right, int(episode.solved() and len(log) <= shortest(rules, scene) + 2)


# ---- knowledge, task by task ------------------------------------------------------------
class Knowledge:
    """Walk a lifetime's recorded changes and count false facts and what they led to."""
    def __init__(self):
        self.changes = dict(established=[], supposed=[])
        self.visited = []
        self.truths = []

    def false(self, facts, cache):
        """Facts false in every visited world, taking the world that explains the memory best."""
        total = 0
        for name, held in facts.items():
            counts = []
            for index, truth in enumerate(self.truths):
                wrong = cache.setdefault((index, name), {})
                for fact in held:
                    if fact not in wrong:
                        wrong[fact] = is_false(truth, fact)
                counts.append(sum(wrong[fact] for fact in held))
            total += min(counts)
        return total


def consequences(rules, truth, scene, log, assumed):
    """(failed actions explained by a false assumption, needless actions explained by one).
    `assumed`: unestablished facts of the memory she acted from, as the task began."""
    wrong = [f for f in assumed if is_false(truth, f)]
    if not wrong:
        return 0, 0
    bad_choice = {}                 # every false belief about a choice rule, taken together
    for f in wrong:
        if f[0] == "c":
            key = f[2], tuple(f[3:6])
            bad_choice[key] = bad_choice.get(key, 0) | f[6]
    bad_no = {f[1] for f in wrong if f[0] == "rn"}
    bad_yes = {f[1] for f in wrong if f[0] == "ry"}
    wanted = set()
    for goal in scene.goals:
        wanted |= needed(rules, scene.targets, goal)
    episode = Episode(rules, scene)
    failed = needless = 0

    def pair(i, j):
        return pair_of(scene.targets[i], scene.targets[j])

    for target, choice, advanced in log:
        before = list(episode.dials)
        episode.step((target, choice))
        if not advanced:
            key = before[target], scene.targets[target]
            by_choice = key in bad_choice and bad_choice[key] >> choice & 1
            ignored = any(before[j] < TOP and j != target and pair(target, j) in bad_no
                          and rules.requires(scene.targets[target], scene.targets[j])
                          for j in range(len(before)))
            failed += bool(by_choice or ignored)
        elif target not in wanted:
            needless += any(pair(i, target) in bad_yes for i in wanted if i != target)
    return failed, needless


def pair_of(target, other):
    from stage12.learner import pair_id
    return pair_id(target, other)


def knowledge(row, worlds, labels, kind=None):
    """Per task: false established facts, false unestablished facts, success, consequences."""
    walker = Knowledge()
    streams = {key: unpack([c for v in row["visits"] for c in v[key]])
               for key in ("established", "supposed")}
    cache_e, cache_s = {}, {}
    out = dict(established=[], supposed=[], success=[], failed=[], wasted_failed=[],
               wasted_needless=[], visit=[], facts_established=[], facts_held=[])
    held, kept = {}, {}
    for number, visit in enumerate(row["visits"]):
        w = visit["world"]
        if w not in walker.visited:
            walker.visited.append(w)
            walker.truths = [Truth(worlds[i]) for i in walker.visited]
            cache_e, cache_s = {}, {}
        own = Truth(worlds[w])
        phase = number if kind is None else f"{kind}{number}"
        for index, log in enumerate(visit["logs"]):
            scene = scene_for(worlds[w], labels[w], row["seed"], phase, index)
            used = visit["acted"][index]
            name = "scratch" if used is None else str(used)
            assumed = held.get(name, set()) - kept.get(name, set())
            failed, needless = consequences(worlds[w], own, scene, log, assumed)
            kept, held = next(streams["established"]), next(streams["supposed"])
            kept = {k: set(v) for k, v in kept.items()}
            held = {k: set(v) for k, v in held.items()}
            unestablished = {k: v - kept.get(k, set()) for k, v in held.items()}
            out["established"].append(walker.false(kept, cache_e))
            out["supposed"].append(walker.false(unestablished, cache_s))
            out["success"].append(visit["success"][index])
            out["failed"].append(sum(not a for _, _, a in log))
            out["wasted_failed"].append(failed)
            out["wasted_needless"].append(needless)
            out["visit"].append(number)
            out["facts_established"].append(sum(map(len, kept.values())))
            out["facts_held"].append(sum(map(len, held.values())))
    return out


def knowledge_summary(traces):
    tasks = sum(len(t["success"]) for t in traces)
    flat = {key: [v for t in traces for v in t[key]] for key in traces[0]}
    clean = [i for i, v in enumerate(flat["supposed"]) if not v]
    wrong = [i for i, v in enumerate(flat["supposed"]) if v]
    return dict(
        lifetimes=len(traces), tasks=tasks,
        established_ever_false=sum(max(t["established"]) > 0 for t in traces),
        established_most=max(max(t["established"]) for t in traces),
        assumed_false_share_of_tasks=len(wrong) / tasks,
        assumed_false_most=max(flat["supposed"]),
        success=mean(flat["success"]),
        facts_established_at_end=mean(t["facts_established"][-1] for t in traces),
        facts_held_at_end=mean(t["facts_held"][-1] for t in traces),
        success_without=mean(flat["success"][i] for i in clean),
        success_with=mean(flat["success"][i] for i in wrong) if wrong else None,
        failed_actions_without=mean(flat["failed"][i] for i in clean),
        failed_actions_with=mean(flat["failed"][i] for i in wrong) if wrong else None,
        failed_actions_from_false_assumption=sum(flat["wasted_failed"]),
        needless_actions_from_false_assumption=sum(flat["wasted_needless"]))


# ---- transfer ---------------------------------------------------------------------------
def score(curve):
    """Share of D's questions solved, averaged over D tasks 1 to 30."""
    return mean(curve[1:31])


def interval(per_world):
    """(mean, 95% bounds) with the D world as the unit."""
    k = len(per_world)
    centre = mean(per_world)
    spread = (sum((v - centre) ** 2 for v in per_world) / (k - 1)) ** 0.5
    half = T95[k - 1] * spread / k ** 0.5
    return centre, centre - half, centre + half


def gains(mine, wiped, key="curve"):
    """{D world: [gain per lifetime]}; each lifetime against the new learner on the same D world,
    seed and questions."""
    base = {(tuple(r["sets"]), r["seed"]): score(r["visits"][4][key]) for r in wiped}
    out = {}
    for row in mine:
        curve = row[key] if row["arm"] == "truth" else row["visits"][4][key]
        out.setdefault(tuple(row["sets"]), []).append(
            score(curve) - base[tuple(row["sets"]), row["seed"]])
    return out


def transfer(new, wiped, truth, key="curve"):
    mine, ceiling = gains(new, wiped, key), gains(truth, wiped, key)
    worlds = sorted(mine)
    if len(worlds) < 2:
        return dict(d_worlds=len(worlds), measurable=False)
    her = [mean(mine[w]) for w in worlds]
    top = [mean(ceiling[w]) for w in worlds]
    h, h_low, h_high = interval(her)
    t, t_low, t_high = interval(top)
    return dict(d_worlds=len(worlds), her=h, her_low=h_low, her_high=h_high, truth=t,
                truth_low=t_low, truth_high=t_high, ratio=h / t if t else None,
                measurable=bool(len(worlds) >= WORLDS_NEEDED and t_low > 0),
                per_world={"+".join(w): [round(her[i], 4), round(top[i], 4)]
                           for i, w in enumerate(worlds)})


def transfer_passes(moved):
    return bool(moved["measurable"] and moved["her_low"] > 0
                and 5 * moved["her"] >= 4 * moved["truth"])


# ---- the rows ---------------------------------------------------------------------------
def by_arm(rows, arm):
    out = [r for r in rows if r["arm"] == arm]
    return sorted(out, key=lambda r: (tuple(r["sets"]), r["seed"]))


def wrong_world(row):
    """(actions from a memory belonging to another world, actions), a visit's first 5 tasks not
    counted. A memory belongs to the first world in whose visit it was acted from in more than
    half the tasks."""
    owner, wrong, total = {}, 0, 0
    for visit in row["visits"]:
        w = visit["world"]
        for index, log in enumerate(visit["logs"]):
            used = visit["acted"][index]
            if index >= SETTLING:
                total += len(log)
                wrong += len(log) * (used is not None and owner.get(used, w) != w)
        for used in set(visit["acted"]) - {None}:
            if used not in owner and visit["acted"].count(used) > len(visit["logs"]) / 2:
                owner[used] = w
    return wrong, total


def core_shares(rows):
    """{"after visit n, world w": pooled share solved with established knowledge only}."""
    out = {}
    for row in rows:
        for number, visit in enumerate(row["visits"]):
            for world, exam in visit.get("core_exams", {}).items():
                out.setdefault(f"after visit {number}, world {int(world)}", []).append(
                    exam["share"])
    return {k: mean(v) for k, v in out.items()}


def at_least_90(shares, keys):
    return all(shares[k] >= 0.9 - 1e-9 for k in keys)


def lifetime_rows(rows, traces):
    """P1, P2, P4, P5, P6, P7 (as recorded), and P3."""
    new, wiped, truth = (by_arm(rows, arm) for arm in ("new", "wiped", "truth"))
    wrong, total = map(sum, zip(*(wrong_world(r) for r in new)))
    figures = dict(
        left_a=mean(r["visits"][0]["probes_after"] for r in new),
        back_in_a=mean(r["visits"][3]["probes_before"] for r in new),
        back_in_a_strict=mean(r["visits"][3]["probes_before_strict"] for r in new),
        first_ten=mean(x for r in new for x in r["visits"][3]["success"][:10]),
        own_after=mean(r["visits"][0]["own_after"] for r in new),
        own_later=mean(r["visits"][2]["own_later"] for r in new),
        wrong_world=wrong / total,
        bytes=max(r["bytes"] for r in new),
        transfer=transfer(new, wiped, truth),
        transfer_strict=transfer(new, wiped, truth, "curve_strict"),
        knowledge=knowledge_summary(traces),
        established_only=core_shares(new))
    checks = dict(
        P1_return=bool(figures["back_in_a"] >= 0.90 - 1e-9
                       and figures["left_a"] - figures["back_in_a"] <= 0.05 + 1e-9),
        P2_first_ten=bool(figures["first_ten"] >= 0.90 - 1e-9),
        P3_transfer=transfer_passes(figures["transfer"]),
        P4_own_memory=bool(figures["own_after"] - figures["own_later"] <= 0.03 + 1e-9),
        P5_wrong_world=bool(figures["wrong_world"] < 0.02),
        # nothing false is established, and enough is: it answers A, B and C by itself
        P6_established=bool(figures["knowledge"]["established_most"] == 0 and at_least_90(
            figures["established_only"],
            ["after visit 0, world 0"] + [f"after visit 2, world {w}" for w in range(3)])),
        P7_memory=bool(figures["bytes"] < 16_000_000))
    return figures, checks


def switching_rows(rows, traces):
    """P9 rapid switching after learning and P10 the twin are rows. Switching from birth
    (cycle6, cycle12) is reported and not judged: there she establishes next to nothing, so
    keeping false facts out proves no protection (owner's decision, PROTOCOL.md)."""
    figures = {}
    for kind in ("protect", "twin", "cycle6", "cycle12"):
        mine = [(r, t) for r, t in zip(rows, traces) if r["kind"] == kind]
        if not mine:
            continue
        entry = figures[kind] = knowledge_summary([t for _, t in mine])
        exams = {}
        for row, _ in mine:
            for number, visit in enumerate(row["visits"]):
                for world, exam in visit.get("exams", {}).items():
                    exams.setdefault(f"after visit {number}, world {int(world)}", []).append(
                        exam["share"])
        entry["exams"] = {k: mean(v) for k, v in exams.items()}
        entry["established_only"] = core_shares([r for r, _ in mine])
    checks = {}
    if "protect" in figures:
        after = len(schedule("protect")) - 1
        checks["P9_switching_after_learning"] = bool(
            figures["protect"]["established_most"] == 0
            and at_least_90(figures["protect"]["established_only"],
                            [f"after visit {after}, world {w}" for w in range(3)])
            and all(figures["protect"]["exams"][f"after visit {after}, world {w}"] >= 0.9 - 1e-9
                    for w in range(3)))
    if "twin" in figures:
        a = [v for k, v in figures["twin"]["exams"].items() if k.endswith("world 0")]
        checks["P10_twin"] = bool(figures["twin"]["established_ever_false"] * TWIN_IN
                                  <= figures["twin"]["lifetimes"] and min(a) >= 0.9 - 1e-9
                                  and at_least_90(figures["twin"]["established_only"],
                                                  [f"after visit {v}, world 0"
                                                   for v in (0, 2, 4)]))
    return figures, checks


# ---- replaying a record -----------------------------------------------------------------
class Replay:
    def __init__(self):
        self.tasks = self.questions = self.wrong = 0

    def exam(self, rules, scenes, share, logs):
        solved = 0
        for scene, log in zip(scenes, logs):
            right, success = play(rules, scene, log)
            self.wrong += not right
            self.questions += 1
            solved += success
        self.wrong += len(logs) != len(scenes) or abs(solved / len(scenes) - share) > 1e-9

    def training(self, rules, label, seed, phase, logs, success=None):
        for index, log in enumerate(logs):
            scene = scene_for(rules, label, seed, phase, index)
            right, solved = play(rules, scene, log)
            self.wrong += not right or (success is not None and solved != success[index])
            self.tasks += 1

    def curve(self, entry, rules, label, seed):
        scenes = probe_scenes(rules, label, seed, set())
        for k in range(len(entry["curve"])):
            for key, kind in (("curve", "carried"), ("curve_strict", "strict")):
                self.exam(rules, scenes, entry[key][k], entry["curve_logs"][k][kind])
        self.training(rules, label, seed, "curve", entry["curve_training"])

    def seen(self, rules, label, seed, phase, count):
        from stage17 import tasks
        out = set()
        for index in range(count):
            scene = scene_for(rules, label, seed, phase, index)
            out.add(tasks.key(rules, scene.targets, scene.goals[0]))
        return out

    def core(self, visit, worlds, asked):
        for v, exam in visit.get("core_exams", {}).items():
            for share, name in (("share", "carried"), ("strict", "strict")):
                self.exam(worlds[int(v)], asked[int(v)], exam[share], exam["logs"][name])

    def lifetime(self, row, worlds, labels):
        seed = row["seed"]
        if row["arm"] == "truth":
            self.curve(row, worlds[3], labels[3], seed)
            return
        first = None
        asked = {}
        for number, visit in enumerate(row["visits"]):
            w = visit["world"]
            rules, label = worlds[w], labels[w]
            if number == 3:
                for key, kind in (("probes_before", "carried"), ("probes_before_strict", "strict")):
                    self.exam(rules, probes_a, visit[key], visit["probes_before_logs"][kind])
            if number == 4:
                self.curve(visit, rules, label, seed)
            self.training(rules, label, seed, number, visit["logs"], visit["success"])
            if row["arm"] == "new" and number < 3:
                asked[w] = probe_scenes(rules, label + "/core", seed, self.seen(
                    rules, label, seed, number, len(visit["logs"])))
                self.core(visit, worlds, asked)
            if number == 0:
                first = self.seen(rules, label, seed, 0, len(visit["logs"]))
                probes_a = probe_scenes(rules, label, seed, first)
            for key, where in (("probes_after", 0), ("a_probes", 2)):
                if number == where:
                    for share, kind in ((key, "carried"), (key + "_strict", "strict")):
                        self.exam(worlds[0], probes_a, visit[share], visit[key + "_logs"][kind])
            for key, where in (("own_after", 0), ("own_later", 2)):
                if number == where and key in visit:
                    scenes = probe_scenes(worlds[0], labels[0] + "/own", seed, first)
                    self.exam(worlds[0], scenes, visit[key], visit[key + "_logs"])

    def switching(self, row, worlds, labels):
        seed, kind = row["seed"], row["kind"]
        from stage17 import tasks
        seen = [set() for _ in worlds]
        probes, asked = {}, {}
        for number, visit in enumerate(row["visits"]):
            w = visit["world"]
            phase = f"{kind}{number}"
            self.training(worlds[w], labels[w], seed, phase, visit["logs"], visit["success"])
            seen[w] |= self.seen(worlds[w], labels[w], seed, phase, len(visit["logs"]))
            if w not in probes:
                probes[w] = probe_scenes(worlds[w], labels[w], seed, seen[w])
                asked[w] = probe_scenes(worlds[w], labels[w] + "/core", seed, seen[w])
            for v, exam in visit.get("exams", {}).items():
                v = int(v)
                for share, name in (("share", "carried"), ("strict", "strict")):
                    self.exam(worlds[v], probes[v], exam[share], exam["logs"][name])
            self.core(visit, worlds, asked)
