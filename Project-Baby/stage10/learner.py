"""Relations learned from public outcomes, kept in one or several contexts. No world imports.

Knowledge is (a) which choice (0..3) advances a dial step for a marking pair and (b) which
prerequisite a marking pair has. A prerequisite candidate is "none" (bit 0) or "all targets
whose marking `axis` equals `value`" (bit 1 + 4 * axis + value). Sets of candidates only shrink
on evidence; generalisation across pairs is recomputed from them at decision time.
"""
from copy import deepcopy

ARMS = ("baby", "conventional", "blank")
TOP = 2
ANY_CHOICE = 15
MAX_CONTEXTS = 4


def bit(axis, value):
    return 1 << (1 + 4 * axis + value)


def candidates_for(marking):
    mask = 1
    for axis in (0, 1):
        for value in range(4):
            if value != marking[axis]:
                mask |= bit(axis, value)
    return mask


def axis_mask(axis):
    return 1 | sum(bit(axis, v) for v in range(4))


def satisfied(targets, dials, target):
    """Candidates that would not block `target` in this state."""
    mask = 1
    for axis in (0, 1):
        for value in range(4):
            if all(dials[i] == TOP for i, m in enumerate(targets)
                   if i != target and m[axis] == value):
                mask |= bit(axis, value)
    return mask


class Contradiction(Exception):
    def __init__(self, kind, step, marking):
        super().__init__(kind)
        self.kind, self.step, self.marking = kind, step, marking


class Knowledge:
    def __init__(self):
        self.choice = {}       # (step, marking) -> possible-choice mask
        self.proof = {}        # (step, marking) -> [(choice, advanced, episode)]
        self.gate = {}         # marking -> candidate mask
        self.gate_proof = {}   # marking -> [(eliminated mask, episode)]
        self.used = 0

    # ---- generalisation --------------------------------------------------------
    def groups(self, step, axis):
        out = {}
        for (s, marking), mask in self.choice.items():
            if s == step:
                key = marking[axis]
                out[key] = out.get(key, ANY_CHOICE) & mask
        return out

    def axes(self, step):
        return [a for a in (0, 1) if all(self.groups(step, a).values())]

    def scores(self, step, marking):
        own = self.choice.get((step, marking), ANY_CHOICE)
        total = [0.0] * 4
        for axis in self.axes(step):
            group = self.groups(step, axis)
            mask = group.get(marking[axis], ANY_CHOICE) & own
            weight = 1.0 if marking[axis] in group else 0.1
            if mask:
                for b in range(4):
                    if mask >> b & 1:
                        total[b] += weight / mask.bit_count()
        for b in range(4):
            if own >> b & 1:
                total[b] += 0.02 / own.bit_count()
        norm = sum(total)
        return [v / norm for v in total]

    def gates(self, marking):
        own = self.gate.get(marking, candidates_for(marking))
        union = 0
        for axis in (0, 1):
            groups = {}
            for other, mask in self.gate.items():
                key = other[axis]
                groups[key] = groups.get(key, axis_mask(axis)) & mask
            if all(groups.values()):
                union |= groups.get(marking[axis], axis_mask(axis)) & own
        return union & candidates_for(marking) or own

    # ---- evidence --------------------------------------------------------------
    def advanced(self, step, marking, choice, met, episode):
        mask = self.choice.get((step, marking), ANY_CHOICE)
        if not mask >> choice & 1:
            raise Contradiction("choice", step, marking)
        self.choice[step, marking] = 1 << choice
        self.proof.setdefault((step, marking), []).append((choice, True, episode))
        if not self.axes(step):
            raise Contradiction("general", step, marking)
        self.exclude(step, marking, ~met, episode)

    def exclude(self, step, marking, eliminated, episode):
        """Remove prerequisite candidates that the evidence rules out."""
        old = self.gate.get(marking, candidates_for(marking))
        new = old & ~eliminated
        if not new:
            raise Contradiction("gate", step, marking)
        self.gate[marking] = new
        self.gate_proof.setdefault(marking, []).append((old & eliminated, episode))

    def failed(self, step, marking, choice, met, episode):
        """True if the failure could be explained; False if it stays ambiguous."""
        known = self.choice.get((step, marking), ANY_CHOICE)
        if not self.gates(marking) & ~met:       # surely not blocked
            if known == 1 << choice:
                raise Contradiction("choice", step, marking)
            mask = known & ~(1 << choice)
            if not mask:
                raise Contradiction("choice", step, marking)
            self.choice[step, marking] = mask
            self.proof.setdefault((step, marking), []).append((choice, False, episode))
            return True
        if known == 1 << choice:                 # right choice, so something blocked it
            self.exclude(step, marking, met, episode)
            return True
        return False

    def forget(self, error):
        step, marking = error.step, error.marking
        if error.kind == "gate":
            for axis in (0, 1):
                for other in [m for m in self.gate if m[axis] == marking[axis]]:
                    del self.gate[other]
                    self.gate_proof.pop(other, None)
            return
        axes = self.axes(step)
        if len(axes) == 1:
            drop = [k for k in self.choice if k[0] == step and k[1][axes[0]] == marking[axes[0]]]
        elif error.kind == "general":
            drop = [k for k in self.choice if k[0] == step]
        else:
            drop = [(step, marking)]
        for key in drop:
            self.choice.pop(key, None)
            self.proof.pop(key, None)

    def violations(self):
        """Stored rules that disagree with their own recorded evidence."""
        bad = 0
        for key, mask in self.choice.items():
            for choice, did, _ in self.proof.get(key, []):
                bad += (did and not mask >> choice & 1) or (not did and bool(mask >> choice & 1))
            bad += not self.proof.get(key)
        for marking, mask in self.gate.items():
            bad += any(mask & gone for gone, _ in self.gate_proof.get(marking, []))
        return int(bad)

    def source(self, step, marking):
        """(relation identity, episode it was first learned) behind a decision, or None."""
        if (step, marking) in self.proof:
            return (step, "pair", marking), self.proof[step, marking][0][2]
        for axis in self.axes(step):
            found = [self.proof[k][0][2] for k in self.proof
                     if k[0] == step and k[1][axis] == marking[axis]]
            if found:
                return (step, axis, marking[axis]), min(found)
        return None


class Learner:
    def __init__(self, arm="baby"):
        if arm not in ARMS:
            raise ValueError("Unknown arm " + str(arm))
        self.arm = arm
        self.contexts = [Knowledge()]
        self.current = 0
        self.frozen = False
        self.episode = -1
        self.stats = dict(certain=0, uncertain_learning=0, uncertain_frozen=0, stopped=0,
                          switches=0, new_contexts=0, revisions=0)
        self.start(None)

    @property
    def know(self):
        return self.contexts[self.current]

    def start(self, scene):
        if self.arm == "blank" and scene is not None and not self.frozen:
            self.contexts, self.current = [Knowledge()], 0
        if scene is not None:
            self.episode += 1
        self.scene = scene
        self.tried = {}      # (target, step, complete set) -> failed choice mask
        self.suspect = set()
        self.seen = []       # this episode's outcomes, for choosing a context
        self.pending = {}    # (target, step, choice) -> prerequisite states at unexplained failures
        self.sources = []

    # ---- acting ----------------------------------------------------------------
    def _target(self, dials, i, path):
        if dials[i] == TOP or i in path:
            return None
        targets = self.scene.targets
        marking = targets[i]
        possible = self.know.gates(marking)
        met = satisfied(targets, dials, i)
        present = [(axis, value) for axis in (0, 1) for value in range(4)
                   if possible & bit(axis, value)
                   and any(j != i and m[axis] == value for j, m in enumerate(targets))]
        # Try the target once nothing, or any one possible prerequisite, may suffice. A
        # failure then rules candidates out; completing every candidate never would.
        if i not in self.suspect and (possible & 1 or any(met & bit(*c) for c in present)):
            return i
        width = [sum(bool(possible & bit(a, v)) for v in range(4)) for a in (0, 1)]
        for axis, value in sorted(present, key=lambda c: width[c[0]]):
            if not met & bit(axis, value):
                for j, other in enumerate(targets):
                    if j != i and other[axis] == value and dials[j] < TOP:
                        found = self._target(dials, j, path | {i})
                        if found is not None:
                            return found
        return i

    def choose(self, dials, held):
        scene = self.scene
        for _ in range(len(scene.targets) + 1):
            target = None
            for goal in scene.goals:
                target = self._target(dials, goal, frozenset())
                if target is not None:
                    break
            if target is None:
                break
            step = dials[target]
            done = tuple(d == TOP for d in dials)
            rejected = self.tried.get((target, step, done), 0)
            scores = self.know.scores(step, scene.targets[target])
            allowed = [b for b in range(4) if not rejected >> b & 1 and scores[b] > 0]
            if not allowed:
                allowed = [b for b in range(4) if not rejected >> b & 1]
            if allowed:
                best = max(allowed, key=scores.__getitem__)
                if sum(s > 0.1 for s in scores) > 1:
                    self.stats["uncertain_frozen" if self.frozen else "uncertain_learning"] += 1
                else:
                    self.stats["certain"] += 1
                if scene.family == "bench":
                    return ("press", target, best)
                if held != best:
                    return ("take", scene.items.index(best))
                return ("use", target)
            if target in self.suspect:
                break
            self.suspect.add(target)
        self.stats["stopped"] += 1
        return None

    # ---- learning --------------------------------------------------------------
    def _apply(self, know, record, pending):
        """Feed one outcome to a context. Raises Contradiction."""
        target, step, choice, advanced, dials = record
        marking = self.scene.targets[target]
        met = satisfied(self.scene.targets, dials, target)
        if advanced:
            know.advanced(step, marking, choice, met, self.episode)
            for earlier in pending.pop((target, step, choice), []):
                know.exclude(step, marking, earlier, self.episode)
        elif not know.failed(step, marking, choice, met, self.episode):
            pending.setdefault((target, step, choice), []).append(met)

    def observe(self, dials_before, held_before, action, advanced):
        if action[0] == "take":
            return
        target = action[1]
        choice = action[2] if action[0] == "press" else held_before
        step = dials_before[target]
        marking = self.scene.targets[target]
        if advanced:
            self.sources.append(self.know.source(step, marking))
        else:
            done = tuple(d == TOP for d in dials_before)
            key = (target, step, done)
            self.tried[key] = self.tried.get(key, 0) | 1 << choice
            if self.know.scores(step, marking)[choice] > 0.8 and self.know.gates(marking) & ~1:
                self.suspect.add(target)
        if self.frozen:
            return
        record = (target, step, choice, advanced, tuple(dials_before))
        self.seen.append(record)
        backup = deepcopy(self.pending)
        trial = deepcopy(self.know)
        try:
            self._apply(trial, record, self.pending)
            self.contexts[self.current] = trial
            trial.used = self.episode
        except Contradiction as error:
            self.pending = backup
            self._resolve(record, error)
            self.tried = {k: v for k, v in self.tried.items() if k[0] != target}
            if not advanced:
                done = tuple(d == TOP for d in dials_before)
                self.tried[target, step, done] = 1 << choice

    def _resolve(self, record, error):
        if self.arm == "baby":
            # Does a remembered context explain everything seen this episode?
            order = sorted(range(len(self.contexts)), key=lambda i: -self.contexts[i].used)
            for index in order:
                if index == self.current:
                    continue
                trial, pending = deepcopy(self.contexts[index]), {}
                try:
                    for seen in self.seen:
                        self._apply(trial, seen, pending)
                except Contradiction:
                    continue
                trial.used = self.episode
                self.contexts[index] = trial
                self.current, self.pending = index, pending
                self.stats["switches"] += 1
                return
        revised = deepcopy(self.know)
        revised.forget(error)
        try:
            self._apply(revised, record, self.pending)
        except Contradiction as again:
            revised.forget(again)
            revised.choice.pop((again.step, again.marking), None)
            revised.proof.pop((again.step, again.marking), None)
        revised.used = self.episode
        self.stats["revisions"] += 1
        if self.arm != "baby":
            self.contexts[self.current] = revised
            return
        self.stats["new_contexts"] += 1
        if len(self.contexts) < MAX_CONTEXTS:
            self.contexts.append(revised)
            self.current = len(self.contexts) - 1
        else:
            others = [i for i in range(len(self.contexts)) if i != self.current]
            self.current = min(others, key=lambda i: self.contexts[i].used)
            self.contexts[self.current] = revised

    def violations(self):
        return sum(k.violations() for k in self.contexts)
