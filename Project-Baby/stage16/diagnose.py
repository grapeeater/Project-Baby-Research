"""Used worlds only: why does the first affected task after a law returns fail?"""
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product

from stage11.env import MAX_ACTIONS, SLACK, Episode
from stage12 import study as xii
from stage12.learner import pair_id
from stage15 import measure as xv
from stage16.explore import FAMILIES
from stage16.measure import ARMS


def run(task):
    name, seed = task
    rules = xv.family(name, seed)
    learner = ARMS[sys.argv[1]]("baby")
    out, waiting = [], False
    for index in range(180):
        scene = xii.training_scene(rules, name, seed, index)
        changed = xii.changed_at("alternate", index)
        if index in xii.SWITCHES:
            waiting = True
        level = learner.level(scene)
        learner.start(scene)
        episode = Episode(rules, scene, changed)
        limit = episode.shortest() + SLACK
        trail, before_stats, before_context = [], dict(learner.stats), learner.current
        for _ in range(MAX_ACTIONS):
            before = tuple(episode.dials)
            action = learner.choose(before)
            if action is None:
                break
            i, choice = action
            step, attrs = before[i], scene.targets[i]
            testing = learner.challenge is not None and learner.challenge[0] == i
            know = learner.contexts[learner.current]
            verified = know.own.get((step, attrs))
            verified = verified is not None and not verified & (verified - 1)
            blocked = episode.blocked(i)
            wrong_choice = choice != rules.right(changed, step, attrs)
            open_ = {pair_id(attrs, t) for j, t in enumerate(scene.targets)
                     if j != i and before[j] < 2}
            shown = step > 0 or open_ <= learner.relations.no
            advanced = episode.step(action)
            current = learner.current
            learner.observe(before, action, advanced)
            if not advanced:
                trail.append(("test" if testing else "blocked" if blocked else "wrong",
                              verified, shown, wrong_choice, current != learner.current))
            if episode.solved():
                break
        learner.finish(level, episode.solved(), len(scene.targets))
        used = len(learner.tried) and 0
        if waiting and xii.affected(rules, scene):
            waiting = False
            steps = learner.stats["decisions"] - before_stats["decisions"]
            success = episode.solved() and steps <= limit
            out.append(dict(success=success, trail=trail, contexts=len(learner.contexts),
                            switched=learner.stats["switches"] - before_stats["switches"],
                            new=learner.stats["new_contexts"] - before_stats["new_contexts"]))
    return name, out


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(run, product(FAMILIES, range(72001, 72013))))
    every = [r for _, out in rows for r in out]
    bad = [r for r in every if not r["success"]]
    print("returns", len(every), "failed", len(bad))
    why = Counter()
    for r in bad:
        trail = r["trail"]
        wrong = [t for t in trail if t[3]]
        if not wrong:
            why["no wrong-choice failure"] += 1
        elif r["new"]:
            why["made a new memory instead of returning"] += 1
        elif not r["switched"]:
            first = wrong[0]
            why[f"never switched (first wrong: verified={first[1]} blame provable={first[2]})"] += 1
        else:
            why["switched but too late"] += 1
    for k, v in why.most_common():
        print(f"{v:4}  {k}")
    print("failed actions in failed returns, by kind:", Counter(t[0] for r in bad for t in r["trail"]))
    print("first wrong-choice failure:", Counter(
        (f"verified={w[0][1]} provable={w[0][2]} switched_then={w[0][4]}")
        for r in bad for w in [[t for t in r["trail"] if t[3]]] if w).most_common(6))
    for r in bad[:5]:
        print(r["trail"][:8], r["switched"], r["new"], r["contexts"])
