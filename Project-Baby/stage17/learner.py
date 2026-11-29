"""Stage XVII learners.

`Sighted` adds only what the new world makes visible: a locked target is not acted on. The Child and
the Stage XVI learner are given it so they stay fair controls.

`Planning` also learns, from the locks she sees happen, which targets lock which, with the same
explanation machinery she uses for prerequisites. Only a lock she saw happen, or saw not happen, is
stored. Her planner is written, not learned: before acting on a target she first completes whatever
needed target she thinks it would lock; between two goals she takes the one she thinks can be
finished in the fewest actions; and she pays to look only if what she should do would differ between
the values the hidden attribute could have. What the planner consults is what she learned.
"""
from stage11.env import TOP, Scene
from stage12.learner import ANY, pair_id
from stage13.learner import Tiered
from stage14.learner import Testing
from stage16.learner import Returning

SUSPECT = 0.2      # chance of a lock at which an order is changed to avoid it
BELIEVE = 0.5      # chance at which a goal is written off as impossible
SURE = 0.9         # a choice scored below this is not known


class Sighted:
    locked = frozenset()

    def choose(self, dials, locked=frozenset()):
        self.locked = locked
        done = tuple(d == TOP for d in dials)
        for i in locked:                       # nothing can be tried on a locked target
            self.tried[i, dials[i], done] = ANY
        return super().choose(dials)

    def _resolve(self, dials, done, i, path, *more):
        if i in self.locked:
            return None
        return super()._resolve(dials, done, i, path, *more)

    def see_locks(self, finished, newly, spared):
        pass


class Child(Sighted, Testing):
    pass


class Previous(Sighted, Returning):
    pass


class Planning(Sighted, Returning):
    def __init__(self, arm="baby"):
        super().__init__(arm)
        self.locking = Tiered()          # "completing the first locks the second"

    def see_locks(self, finished, newly, spared):
        if self.frozen:
            return
        targets = self.scene.targets
        for j in sorted(newly):
            self.locking.one_of([pair_id(targets[finished], targets[j])])
        self.locking.deny({pair_id(targets[finished], targets[j]) for j in spared})

    def _lock_chance(self, i, j):
        return self.locking.probability(self.scene.targets[i], self.scene.targets[j])

    # ---- a hidden value --------------------------------------------------------------
    def worth_looking(self, scene, h, k):
        """Would what she should do differ between the values the hidden attribute of target h
        could have? Returns (look?, the scene to act on if she does not)."""
        goal = scene.goals[0]
        others = scene.targets[:h] + scene.targets[h + 1:]
        scenes, views = [], set()
        for value in range(4):
            attrs = tuple(value if i == k else v for i, v in enumerate(scene.targets[h]))
            if attrs in others:
                continue
            filled = Scene(scene.targets[:h] + (attrs,) + scene.targets[h + 1:], scene.goals)
            self.start(filled)
            need, first, _ = self.plan((0,) * len(filled.targets), goal)
            if h not in need:
                views.add((frozenset(need), None, None))
            else:
                choices = []
                for step in range(TOP):
                    scores = self.contexts[self.current].scores(step, attrs)
                    best = max(range(4), key=scores.__getitem__)
                    choices.append(best if scores[best] >= SURE else ("unsure", value))
                orders = frozenset((a, b) for a in need for b in need
                                   if h in (a, b) and a != b
                                   and (self._needs(a, b) > 0.5 or b in first.get(a, ())))
                views.add((frozenset(need), tuple(choices), orders))
            scenes.append(filled)
        return len(views) > 1, scenes[0]

    # ---- planning ------------------------------------------------------------------
    def plan(self, dials, goal):
        """What completing `goal` seems to involve: the unfinished targets needed, the orders
        that avoid suspected locks, and whether it seems impossible."""
        need, stack = {goal}, [goal]
        while stack:
            i = stack.pop()
            for j in range(len(dials)):
                if j != i and j not in need and dials[j] < TOP and self._needs(i, j) > 0.5:
                    need.add(j)
                    stack.append(j)
        before = {a: {b for b in need if b != a and self._needs(a, b) > 0.5} for a in need}

        def comes_after(a, b):              # must a already be complete before b can be?
            seen, stack = set(), [b]
            while stack:
                for c in before[stack.pop()]:
                    if c == a:
                        return True
                    if c not in seen:
                        seen.add(c)
                        stack.append(c)
            return False

        suspects = sorted(((self._lock_chance(a, b), a, b) for a in need for b in need if a != b),
                          reverse=True)
        first, impossible = {}, bool(need & self.locked)
        for chance, a, b in suspects:
            if chance <= SUSPECT:
                break
            if comes_after(a, b):           # b only after a, yet a seems to lock b
                impossible = impossible or chance > BELIEVE
                continue
            before[a].add(b)
            first.setdefault(a, []).append(b)
        return need, first, impossible

    def choose(self, dials, locked=frozenset()):
        self.locked = locked
        scene = self.scene
        if len(scene.goals) > 1:
            def appeal(goal):
                need, _, impossible = self.plan(dials, goal)
                return impossible, sum(TOP - dials[i] for i in need)

            ordered = tuple(sorted(scene.goals, key=appeal))
            self.scene = Scene(scene.targets, ordered)
        return super().choose(dials, locked)

    def _resolve(self, dials, done, i, path, *more):
        found = super()._resolve(dials, done, i, path, *more)
        if path or found is None:
            return found
        first = self.plan(dials, i)[1]      # i is a goal: apply its lock-avoiding order
        seen = {found}
        while True:
            for other in first.get(found, ()):
                if dials[other] == TOP:
                    continue
                instead = super()._resolve(dials, done, other, frozenset({found}))
                if instead is not None and instead not in seen:
                    found = instead
                    seen.add(found)
                    break
            else:
                return found
