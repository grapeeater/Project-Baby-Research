"""Long tasks, with the Stage XI interface unchanged."""
from stage11.env import TUPLES, Scene, closure


def depth_of(rules, targets, goal):
    """Longest chain of prerequisites below a target, counting itself, within the scene."""
    memo = {}

    def visit(i):
        if i not in memo:
            memo[i] = 1 + max((visit(j) for j, other in enumerate(targets)
                               if j != i and rules.requires(targets[i], other)), default=0)
        return memo[i]

    return visit(goal)


def long_scene(rules, rng, size, distractors=2, min_depth=5, pool=TUPLES):
    """A scene whose single goal needs exactly `size` targets, with a chain of at least
    `min_depth`, or None."""
    for _ in range(300):
        needed = [rng.choice(pool)]
        while len(needed) < size:
            tip = needed[-1]
            options = [u for u in pool if u not in needed and rules.requires(tip, u)]
            if not options or rng.random() < 0.3:          # branch from somewhere else
                options = [u for u in pool if u not in needed
                           and any(rules.requires(t, u) for t in needed)]
            if not options:
                break
            needed.append(rng.choice(options))
        if len(needed) < size:
            continue
        spare = [u for u in pool if u not in needed
                 and not any(rules.requires(t, u) for t in needed)]
        if len(spare) < distractors:
            continue
        targets = needed + rng.sample(spare, distractors)
        if depth_of(rules, targets, 0) < min_depth or len(closure(rules, targets, (0,))) != size:
            continue
        order = rng.sample(range(len(targets)), len(targets))
        return Scene(tuple(targets[i] for i in order), (order.index(0),))
    return None
