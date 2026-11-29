"""Feasibility, used worlds only: a setback, and a choice between two routes. No new learner code."""
import json
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
from pathlib import Path
from random import Random

from stage11.env import SLACK, TOP, Episode, Scene, closure
from stage17.env import long_scene
from stage17.explore import ARMS, WORLDS, mean, trained


def setback_attempt(learner, rules, scene, rng):
    """One completed needed target (not the goal) is reset, unannounced, once. The redo costs
    two actions, so the allowance is shortest + SLACK + TOP."""
    copy = deepcopy(learner)
    copy.frozen = True
    copy.start(scene)
    episode = Episode(rules, scene, False)
    shortest = episode.shortest()
    need = closure(rules, scene.targets, scene.goals)
    trigger, hit, used = rng.randrange(1, len(need)), False, 0
    while used < shortest + SLACK + TOP and not episode.solved():
        before = tuple(episode.dials)
        action = copy.choose(before)
        if action is None:
            break
        copy.observe(before, action, episode.step(action))
        used += 1
        done = [i for i in need if episode.dials[i] == TOP and i not in scene.goals]
        if not hit and len(done) >= trigger:
            episode.dials[rng.choice(done)] = 0
            hit = True
    return dict(success=episode.solved(), hit=hit)


def route_scene(rules, rng):
    """Two goals, either suffices; their needed sets are separate and differ by 2+ targets."""
    for _ in range(300):
        short = long_scene(rules, rng, rng.choice((3, 4)), 0, 2)
        long = long_scene(rules, rng, 6, 0, 3)
        if short is None or long is None or set(short.targets) & set(long.targets):
            continue
        targets = list(short.targets) + list(long.targets)
        goals = [short.goals[0], len(short.targets) + long.goals[0]]
        a, b = (closure(rules, targets, (g,)) for g in goals)
        if a & b or len(b) - len(a) < 2:
            continue
        order = rng.sample(range(len(targets)), len(targets))
        where = {old: new for new, old in enumerate(order)}
        listed = [where[g] for g in goals]
        rng.shuffle(listed)
        return Scene(tuple(targets[i] for i in order), tuple(listed)), where[goals[0]]
    return None


def route_attempt(learner, rules, scene, short_goal):
    copy = deepcopy(learner)
    copy.frozen = True
    copy.start(scene)
    episode = Episode(rules, scene, False)
    best = TOP * len(closure(rules, scene.targets, (short_goal,)))
    for used in range(1, 41):
        before = tuple(episode.dials)
        action = copy.choose(before)
        if action is None:
            break
        copy.observe(before, action, episode.step(action))
        done = [g for g in scene.goals if episode.dials[g] == TOP]
        if done:
            return dict(shortest_route=done[0] == short_goal, within=used <= best + SLACK)
    return dict(shortest_route=False, within=False)


def run(task):
    name, seed, arm = task
    rules, learner, seen = trained(name, seed, arm)
    setbacks, routes = [], []
    for index in range(20):
        rng = Random(f"xvii-setback/{name}/{seed}/{index}")
        scene = long_scene(rules, rng, 5 + index % 3, 2, 3)
        if scene is not None:
            setbacks.append(setback_attempt(learner, rules, scene, rng))
        rng = Random(f"xvii-route/{name}/{seed}/{index}")
        made = route_scene(rules, rng)
        if made is not None:
            routes.append(route_attempt(learner, rules, *made))
    return dict(family=name, seed=seed, arm=arm, setbacks=setbacks, routes=routes)


if __name__ == "__main__":
    work = list(product(WORLDS, range(72001, 72005), ARMS))
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, work, chunksize=1))
    out = Path(__file__).resolve().parent / "dev"
    (out / "setback-route-1.json").write_text(json.dumps(rows))
    for arm in ARMS:
        mine = [r for r in rows if r["arm"] == arm]
        s = [p for r in mine for p in r["setbacks"] if p["hit"]]
        t = [p for r in mine for p in r["routes"]]
        print(arm, "recovers after setback", mean(p["success"] for p in s), "n", len(s),
              "| takes shorter of two routes", mean(p["shortest_route"] for p in t),
              "| solves within allowance", mean(p["within"] for p in t), "n", len(t))
