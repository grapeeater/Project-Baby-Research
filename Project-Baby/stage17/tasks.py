"""Scene generators for Stage XVII. Each takes the true rules, a Random and (where it matters)
the needed sets seen in training, and returns a task or None. Every task can be finished.

A trap pair is (a, b), both needed, where completing a locks b and nothing about the prerequisites
already forces b to come first.
"""
from stage11.env import TOP, TUPLES, Scene, build_scene
from stage17.env import long_scene
from stage17.world import feasible, locks, must_precede, needed

TRIES = 300


def key(rules, targets, goal):
    return frozenset(targets[i] for i in needed(rules, targets, goal))


def training(rules, rng):
    for _ in range(TRIES):
        scene = build_scene(rules, rng, rng.randrange(1, 4))
        if scene is not None and feasible(rules, scene.targets, scene.goals[0]):
            return scene
    return None


def short(rules, rng, seen, index):
    for attempt in range(10 * TRIES):
        scene = build_scene(rules, rng, 3 + (index + attempt // 400) % 3)
        if (scene is not None and feasible(rules, scene.targets, scene.goals[0])
                and key(rules, scene.targets, scene.goals[0]) not in seen):
            return scene
    return None


def long(rules, rng, size, min_depth=5):
    for _ in range(TRIES):
        scene = long_scene(rules, rng, size, 2, min_depth)
        if scene is not None and feasible(rules, scene.targets, scene.goals[0]):
            return scene
    return None


def trap_pairs(rules, targets, goal):
    need = needed(rules, targets, goal)

    return [(a, b) for a in need for b in need
            if a != b and locks(rules, targets[a], targets[b])
            and b not in needed(rules, targets, a)]      # prerequisites do not force b first


def order_trap(rules, rng, seen, minimum=1):
    for _ in range(10 * TRIES):
        scene = long_scene(rules, rng, rng.randrange(4, 7), 2, 2)
        if (scene is not None and feasible(rules, scene.targets, scene.goals[0])
                and len(trap_pairs(rules, scene.targets, scene.goals[0])) >= minimum
                and key(rules, scene.targets, scene.goals[0]) not in seen):
            return scene
    return None


def _two_routes(rules, rng, sizes, long_size):
    """Two goals with separate needed sets of the given sizes: (targets, goals, short goal)."""
    first = long_scene(rules, rng, rng.choice(sizes), 0, 2)
    if first is None:
        return None
    apart = [u for u in TUPLES if u not in first.targets      # no prerequisite across routes
             and not any(rules.requires(t, u) or rules.requires(u, t) for t in first.targets)]
    second = long_scene(rules, rng, long_size, 0, 3, apart) if apart else None
    if second is None:
        return None
    targets = list(first.targets) + list(second.targets)
    goals = [first.goals[0], len(first.targets) + second.goals[0]]
    a, b = (needed(rules, targets, g) for g in goals)
    if a & b or len(b) - len(a) < 2:
        return None
    order = rng.sample(range(len(targets)), len(targets))
    where = {old: new for new, old in enumerate(order)}
    return tuple(targets[i] for i in order), (where[goals[0]], where[goals[1]])


def route_length(rules, rng):
    """Both routes can be finished; one is at least two targets shorter."""
    for _ in range(TRIES):
        made = _two_routes(rules, rng, (3, 4), 6)
        if made is None or not all(feasible(rules, made[0], g) for g in made[1]):
            continue
        targets, goals = made
        return Scene(targets, tuple(rng.sample(goals, 2))), goals[0]
    return None


def route_trap(rules, rng):
    """The shorter route cannot be finished because of a lock; the longer one can."""
    for _ in range(20 * TRIES):
        made = _two_routes(rules, rng, (3, 4), 6)
        if made is None:
            continue
        targets, goals = made
        if feasible(rules, targets, goals[0]) or not feasible(rules, targets, goals[1]):
            continue
        return Scene(targets, tuple(rng.sample(goals, 2))), goals[1]
    return None


def supports(rules, rng, samples=200):
    """Does a world offer the traps these tasks need? Decided from the rules alone: of `samples`
    branching scenes, at least a twentieth can be finished and hold a trap pair, at most 60% of
    long chains are impossible, and both kinds of two-route task and a long task can be built."""
    trapped = built = 0
    for _ in range(samples):
        scene = long_scene(rules, rng, rng.randrange(4, 7), 2, 2)
        if scene is None:
            continue
        built += 1
        goal = scene.goals[0]
        trapped += (feasible(rules, scene.targets, goal)
                    and bool(trap_pairs(rules, scene.targets, goal)))
    if built < samples / 2 or trapped < built / 20:
        return False
    sizes = [long_scene(rules, rng, 10, 2, 5) for _ in range(40)]
    usable = [s for s in sizes if s is not None]
    if not usable or sum(feasible(rules, s.targets, s.goals[0]) for s in usable) < 0.4 * len(usable):
        return False
    return all(make(rules, rng) is not None for make in (route_length, route_trap, route_trap))


# ---- a hidden value ----------------------------------------------------------------
def with_value(targets, h, k, value):
    changed = tuple(value if i == k else v for i, v in enumerate(targets[h]))
    return targets[:h] + (changed,) + targets[h + 1:]


def candidates(targets, h, k):
    """Values the hidden attribute could have: any that keeps the targets distinct."""
    return [v for v in range(4) if with_value(targets, h, k, v)[h]
            not in targets[:h] + targets[h + 1:]]


def true_view(rules, targets, goal, h):
    """What the right behaviour depends on: the needed set, and if h is in it, its correct
    choices and the orders it takes part in."""
    need = needed(rules, targets, goal)
    if h not in need:
        return frozenset(need), None, None
    before = must_precede(rules, targets, need)
    involved = frozenset((a, b) for a in need for b in before[a] if h in (a, b))
    return (frozenset(need),
            tuple(rules.right(False, s, targets[h]) for s in range(TOP)), involved)


def look(rules, rng, depends):
    """(scene, hidden target, hidden attribute): `depends` says whether the right behaviour
    differs between the values the attribute could have."""
    for _ in range(10 * TRIES):
        scene = build_scene(rules, rng, rng.randrange(3, 6))
        if scene is None:
            continue
        targets, goal = scene.targets, scene.goals[0]
        if not feasible(rules, targets, goal):
            continue
        need = needed(rules, targets, goal)
        pool = sorted(need - {goal}) if depends else [i for i in range(len(targets))
                                                      if i not in need]
        if not pool:
            continue
        h, k = rng.choice(pool), rng.randrange(3)
        views = set()
        for v in candidates(targets, h, k):
            variant = with_value(targets, h, k, v)
            if not feasible(rules, variant, goal):
                break
            views.add(true_view(rules, variant, goal, h))
        else:
            if (len(views) > 1) == depends:
                return scene, h, k
    return None
