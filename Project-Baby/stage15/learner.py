"""The Child learner with a chosen, one-at-a-time test of disputed beliefs and a stated level.

While learning: proven prerequisites are completed first. Among believed, unproven ones she picks
one whose surviving explanations disagree (least tested, then most disputed), completes every
other believed prerequisite, and tries the target with only that one open, so the outcome settles
it. At most one such challenge may fail per episode; an ordinary failed action no longer makes her
obey everything. A belief every explanation shares is also tested until her explanations have
survived TRUST challenges in a row; a refutation takes that trust away.
"""
from math import exp, log

from stage12.learner import ANY, TOP, pair_id
from stage13.learner import vote_each
from stage14.learner import Testing

LOW, PARTIAL, MEDIUM, HIGH = 0, 1, 2, 3
TRUST = 8
WINDOW = 60


class Settling(Testing):
    def __init__(self, arm="baby"):
        super().__init__(arm)
        self.tests = {}        # pair -> times challenged
        self.streak = 0        # challenges in a row that her explanations survived
        self.record = {LOW: [], PARTIAL: [], MEDIUM: [], HIGH: []}   # level -> recent (clean, scene size)

    def start(self, scene):
        super().start(scene)
        self.spent = 0         # failed challenges in this episode
        self.failures_seen = 0
        self.challenge = None  # (target, believed prerequisite deliberately left open)
        self.settled = {}

    def _disputed(self, pair):
        """Do her explanations disagree about this pair? Broader explanations that the same
        facts would support count too, even while a familiar one survives."""
        if pair not in self.settled:
            disputed = not self.unanimous(pair)
            if not disputed and self.relations.yes:
                built = self.relations.broader()
                if built is not None and len(built[0]):
                    said = vote_each(built[0], built[1], [pair])[:, 0]
                    disputed = not said.all()
            self.settled[pair] = disputed
        return self.settled[pair]

    def _choose_challenge(self, i, dials):
        if self.frozen or self.spent or self.failures_seen >= 2 or dials[i] > 0:
            return None
        if not self._worth_testing(i, dials):
            return None
        targets = self.scene.targets
        options = []
        for j in range(len(dials)):
            if j == i or dials[j] == TOP:
                continue
            p, pair = self._needs(i, j), pair_id(targets[i], targets[j])
            if 0.5 < p < 1 and pair not in self.relations.yes:
                disputed = self._disputed(pair)
                if disputed or self.streak < TRUST:
                    options.append((not disputed, self.tests.get(pair, 0), -p * (1 - p), j))
        return min(options)[3] if options else None

    def _resolve(self, dials, done, i, path, leave=frozenset()):
        if dials[i] == TOP or i in path:
            return None
        failed = self.tried.get((i, dials[i], done), 0)
        if dials[i] > 0:
            return i if failed != ANY else None
        left = self._choose_challenge(i, dials) if not failed else None
        if left is not None:
            leave = leave | {left}
        others = sorted((j for j in range(len(dials)) if j != i and dials[j] < TOP),
                        key=lambda j: -self._needs(i, j))
        for j in others:
            p = self._needs(i, j)
            follow = p > 0.5 and j != left
            if follow or (failed and p > 0.25) or (failed == ANY and p > 0):
                found = self._resolve(dials, done, j, path | {i}, leave)
                if found is not None:
                    return found
        if left is not None:
            self.challenge = (i, left)
        return i if failed != ANY else None

    def choose(self, dials):
        self.challenge = None
        action = super().choose(dials)
        if action is not None and self.challenge is not None:
            if action[0] != self.challenge[0]:
                self.challenge = None
        return action

    def observe(self, before, action, advanced):
        i = action[0]
        if self.challenge is not None and self.challenge[0] == i and not self.frozen:
            j = self.challenge[1]
            pair = pair_id(self.scene.targets[i], self.scene.targets[j])
            self.tests[pair] = self.tests.get(pair, 0) + 1
            if not advanced:
                self.spent += 1
                self.streak += 1      # the belief held
            else:
                self.streak = 0       # refuted: explanations must earn trust again
        if not advanced:
            self.failures_seen += 1
        self.settled = {}
        super().observe(before, action, advanced)

    # ---- stated confidence -----------------------------------------------------
    def known_plan(self, scene):
        """The targets needed, if facts alone settle it: every pair from a needed target to
        any other target is proven one way or the other. Otherwise None."""
        targets = scene.targets
        needed, stack = set(scene.goals), list(scene.goals)
        while stack:
            i = stack.pop()
            for j in range(len(targets)):
                if j == i:
                    continue
                pair = pair_id(targets[i], targets[j])
                if pair in self.relations.yes:
                    if j not in needed:
                        needed.add(j)
                        stack.append(j)
                elif pair not in self.relations.no:
                    return None
        return needed

    def believed_plan(self, scene):
        targets = scene.targets
        needed, stack = set(scene.goals), list(scene.goals)
        while stack:
            i = stack.pop()
            for j in range(len(targets)):
                if j != i and j not in needed and                         self.relations.probability(targets[i], targets[j]) > 0.5:
                    needed.add(j)
                    stack.append(j)
        return needed

    def level(self, scene):
        """HIGH: facts settle the plan, or all explanations agree; and choices are known.
        MEDIUM: an explanation covers the plan. PARTIAL: no explanation, but every step she
        expects is proven (steps she does not know of may remain). LOW: otherwise."""
        context = self.contexts[self.current]

        def known(needed):
            return all(max(context.scores(step, scene.targets[i])) >= 0.9
                       for i in needed for step in (0, 1))

        settled = self.known_plan(scene)
        if settled is not None and known(settled):
            return HIGH
        plan = self.believed_plan(scene)
        if not known(plan):
            return LOW
        if self.confident(scene):
            return HIGH
        if self.relations.tier() > 0:
            return MEDIUM
        proven = len(plan) > 1 and all(
            pair_id(scene.targets[i], scene.targets[j]) in self.relations.yes
            for i in plan for j in plan
            if i != j and self.relations.probability(scene.targets[i], scene.targets[j]) > 0.5)
        return PARTIAL if proven else LOW

    def learn_calibration(self, level, clean, size):
        """After a training episode: did it go without a failed action (her own deliberate
        tests aside), and how many targets were in the scene?"""
        self.record[level] = (self.record[level] + [(bool(clean), size)])[-WINDOW:]

    def stated(self, level, size):
        """Chance of success she states: how often recent tasks at this level went cleanly,
        with the trend over scene size carried to this scene's size."""
        rows = self.record[level]
        if not rows:
            return 0.5
        by_size = {}
        for clean, n in rows:
            by_size.setdefault(n, []).append(clean)
        points = [(n, log((sum(v) + 0.5) / (len(v) + 1)), len(v)) for n, v in by_size.items()]
        weight = sum(w for _, _, w in points)
        mean_n = sum(n * w for n, _, w in points) / weight
        mean_y = sum(y * w for _, y, w in points) / weight
        spread = sum(w * (n - mean_n) ** 2 for n, _, w in points)
        slope = (sum(w * (n - mean_n) * (y - mean_y) for n, y, w in points) / spread
                 if spread else 0.0)
        value = mean_y + min(slope, 0.0) * (size - mean_n)
        return min(1.0, exp(value))     # each extra target costs a constant share
