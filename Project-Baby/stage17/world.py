"""Stage XVII world: the Stage XI world plus permanent locks, either-goal tasks and a hidden value.

A family adds one rule to the Stage XI interface:
    locks(self, finished: tuple, other: tuple) -> bool
Completing `finished` permanently locks `other` if `other` is not yet complete. A locked target can
no longer advance, and the lock is visible. A task with two goals is finished by either.
"""
import time

from stage11.env import SLACK, TOP, TUPLES, closure


def locks(rules, finished, other):
    rule = getattr(rules, "locks", None)
    return bool(rule and finished != other and rule(finished, other))


def needed(rules, targets, goal):
    return closure(rules, targets, (goal,))


def must_precede(rules, targets, among):
    """{a: those of `among` that must be complete before a is}: required by a, or locked by it."""
    return {a: {b for b in among if b != a and (rules.requires(targets[a], targets[b])
                                                 or locks(rules, targets[a], targets[b]))}
            for a in among}


def orderable(before):
    left = {a: set(bs) for a, bs in before.items()}
    while left:
        free = [a for a, bs in left.items() if not bs]
        if not free:
            return False
        for a in free:
            del left[a]
        for bs in left.values():
            bs.difference_update(free)
    return True


def feasible(rules, targets, goal):
    return orderable(must_precede(rules, targets, needed(rules, targets, goal)))


def shortest(rules, scene):
    """Fewest actions over the goals that can be reached at all, or None."""
    sizes = [len(needed(rules, scene.targets, g)) for g in scene.goals
             if feasible(rules, scene.targets, g)]
    return TOP * min(sizes) if sizes else None


class Lockless:
    """The same world with no lock rule, for the abilities that existed before locks."""
    def __init__(self, rules):
        self.right, self.requires = rules.right, rules.requires


class Episode:
    def __init__(self, rules, scene, changed=False):
        self.rules, self.scene, self.changed = rules, scene, changed
        self.dials = [0] * len(scene.targets)
        self.locked = set()

    def blocked(self, i):
        targets = self.scene.targets
        return any(j != i and self.dials[j] < TOP and self.rules.requires(targets[i], other)
                   for j, other in enumerate(targets))

    def step(self, action):
        """(advanced, newly locked, spared). The last two are filled only when the action
        completed a target: which unfinished targets it locked, and which it did not."""
        i, choice = action
        if not 0 <= choice < 4:
            raise ValueError("Unknown choice")
        targets, dial = self.scene.targets, self.dials[i]
        ok = (dial < TOP and i not in self.locked and not self.blocked(i)
              and choice == self.rules.right(self.changed, dial, targets[i]))
        newly, spared = set(), set()
        if ok:
            self.dials[i] += 1
            if self.dials[i] == TOP:
                for j, other in enumerate(targets):
                    if j != i and self.dials[j] < TOP and j not in self.locked:
                        (newly if locks(self.rules, targets[i], other) else spared).add(j)
                self.locked |= newly
        return ok, newly, spared

    def solved(self):
        return any(self.dials[g] == TOP for g in self.scene.goals)


def run_episode(learner, rules, scene, changed, limit, view=None):
    """limit=0 gives the shortest solution plus SLACK. `view` is the scene as the learner sees it,
    when that differs from the true one."""
    learner.start(view or scene)
    episode = Episode(rules, scene, changed)
    best = shortest(rules, scene)
    log, false_rules, slowest = [], 0, 0.0
    for _ in range(limit or best + SLACK):
        before = tuple(episode.dials)
        clock = time.perf_counter()
        action = learner.choose(before, frozenset(episode.locked))
        slowest = max(slowest, time.perf_counter() - clock)
        if action is None:
            break
        advanced, newly, spared = episode.step(action)
        clock = time.perf_counter()
        learner.observe(before, action, advanced)
        if newly or spared:
            learner.see_locks(action[0], newly, spared)
        slowest = max(slowest, time.perf_counter() - clock)
        log.append((action[0], action[1], int(advanced)))
        if not learner.frozen:
            false_rules += sum(not mask >> rules.right(changed, step, attrs) & 1
                               for step, attrs, mask in learner.written)
        if episode.solved():
            break
    return dict(success=episode.solved() and len(log) <= best + SLACK, solved=episode.solved(),
                shortest=best, used=len(log), log=log, false_rules=int(false_rules),
                slowest_s=slowest)


def false_locks(rules, relation):
    """Stored lock facts that are untrue."""
    def real(pair):
        return locks(rules, TUPLES[pair // 64], TUPLES[pair % 64])

    return int(sum(real(p) for p in relation.no) + sum(not real(p) for p in relation.yes)
               + sum(not any(real(p) for p in group) for group in relation.some))
