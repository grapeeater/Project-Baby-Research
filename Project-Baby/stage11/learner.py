"""Discovers choice and prerequisite rules from outcomes. Knows the interface, no family.

Choice rules: a table over some feature of one target's attributes. Prerequisite rules: a
conjunction of up to three literals comparing two targets. Both are version spaces: every
hypothesis consistent with the evidence stays and votes, simpler ones with more weight.
Only choices can differ between contexts (the interface says the change leaves prerequisites).
"""
from itertools import combinations

ARMS = ("baby", "blank", "conventional", "ablated")
TOP = 2
ANY = 15
HAZARD = 0.02
MAX_CONTEXTS = 4
TUPLES = tuple((a, b, c) for a in range(4) for b in range(4) for c in range(4))
INDEX = {t: i for i, t in enumerate(TUPLES)}


def pair_bit(target, other):
    return 1 << (INDEX[target] * 64 + INDEX[other])


def _literals():
    """Bit masks over all ordered (target, other) pairs."""
    tests = []
    for k in range(3):
        for d in range(-3, 4):
            tests.append(((k,), lambda t, u, k=k, d=d: t[k] - u[k] == d))
        tests.append(((k,), lambda t, u, k=k: t[k] > u[k]))
        tests.append(((k,), lambda t, u, k=k: t[k] < u[k]))
    for d in range(-9, 10):
        tests.append((("sum",), lambda t, u, d=d: sum(t) - sum(u) == d))
    for n in (1, 2, 3):
        tests.append((("differ",), lambda t, u, n=n: sum(a != b for a, b in zip(t, u)) == n))
    out = []
    for group, test in tests:
        mask = 0
        for t in TUPLES:
            for u in TUPLES:
                if t != u and test(t, u):
                    mask |= pair_bit(t, u)
        out.append((group, mask))
    return out


def _conjunctions():
    literals = _literals()
    seen = {}
    for size, weight in ((1, 1.0), (2, 0.3), (3, 0.05)):
        for chosen in combinations(range(len(literals)), size):
            groups = [literals[i][0] for i in chosen]
            if len(set(groups)) < size:
                continue
            mask = -1
            for i in chosen:
                mask &= literals[i][1]
            if mask and mask not in seen:
                seen[mask] = weight
    return tuple(seen.items())


_SPACE = None


def space():
    global _SPACE
    if _SPACE is None:
        _SPACE = _conjunctions()
    return _SPACE


class Relations:
    """What has been learned about which targets require which."""
    def __init__(self):
        self.no = 0          # pairs proven not required
        self.yes = 0         # pairs proven required
        self.some = []       # at least one pair of each of these is required
        self.alive = None
        self.cache = {}

    def __getstate__(self):             # the surviving set is recomputed from the evidence
        return dict(self.__dict__, alive=None, cache={})

    def deny(self, mask):
        mask &= ~self.yes
        if mask & ~self.no:
            self.no |= mask
            self.alive, self.cache = None, {}
            self._settle()

    def one_of(self, mask):
        mask &= ~self.no
        if mask and not mask & self.yes:
            self.some.append(mask)
            self._settle()

    def _settle(self):
        rest = []
        for mask in self.some:
            mask &= ~self.no
            if not mask or mask & self.yes:
                continue
            if mask & (mask - 1):
                rest.append(mask)
            else:
                self.yes |= mask
                self.alive, self.cache = None, {}
        self.some = rest[-200:]

    def hypotheses(self):
        if self.alive is None:
            self.alive = [(m, w) for m, w in space()
                          if not m & self.no and self.yes & m == self.yes]
        return self.alive

    def probability(self, target, other):
        if target == other:
            return 0.0
        bit = pair_bit(target, other)
        if bit & self.yes:
            return 1.0
        if bit & self.no:
            return 0.0
        value = self.cache.get(bit)
        if value is None:
            alive = self.hypotheses()
            total = sum(w for _, w in alive)
            value = sum(w for m, w in alive if m & bit) / total if total else 0.3
            self.cache[bit] = value
        return value


def _features():
    out = [(lambda a, k=k: a[k], 1.0) for k in range(3)]
    for i, j in combinations(range(3), 2):
        out.append((lambda a, i=i, j=j: (a[i] + a[j]) % 4, 0.3))
        out.append((lambda a, i=i, j=j: (a[i] - a[j]) % 4, 0.3))
        out.append((lambda a, i=i, j=j: (a[i], a[j]), 0.15))
    out.append((lambda a: a, 0.01))
    return out


FEATURES = _features()


class Choices:
    """One context: which choice advances which attribute tuple at each dial step."""
    def __init__(self, own=None, confirmed=()):
        self.own = dict(own or {})       # (step, attrs) -> possible-choice mask
        self.confirmed = set(confirmed)  # entries seen to work in this context, not inherited
        self.tables = None

    def __getstate__(self):
        return dict(own=self.own, confirmed=self.confirmed, tables=None)

    def _fit(self):
        if self.tables is None:
            self.tables = []
            for step in range(TOP):
                fitted = []
                for key, weight in FEATURES:
                    table = {}
                    for (s, attrs), mask in self.own.items():
                        if s == step:
                            k = key(attrs)
                            table[k] = table.get(k, ANY) & mask
                    if all(table.values()):
                        fitted.append((key, weight, table))
                self.tables.append(fitted)
        return self.tables

    def scores(self, step, attrs):
        own = self.own.get((step, attrs), ANY)
        total = [0.0] * 4
        if own & (own - 1):
            for key, weight, table in self._fit()[step]:
                k = key(attrs)
                mask = table.get(k, ANY) & own
                w = weight if k in table else weight * 0.05
                if mask:
                    share = w / mask.bit_count()
                    for b in range(4):
                        if mask >> b & 1:
                            total[b] += share
        for b in range(4):
            if own >> b & 1:
                total[b] += 1e-3
        norm = sum(total)
        return [v / norm for v in total]

    def likelihood(self, step, attrs, choice, advanced):
        own = self.own.get((step, attrs), ANY)
        p = (own >> choice & 1) / own.bit_count()
        p = 0.02 + 0.96 * p
        return p if advanced else 1 - p

    def contradicts(self, step, attrs, choice, advanced):
        own = self.own.get((step, attrs), ANY)
        return (advanced and not own >> choice & 1) or (not advanced and own == 1 << choice)

    def record(self, step, attrs, choice, advanced):
        own = self.own.get((step, attrs), ANY)
        new = 1 << choice if advanced else own & ~(1 << choice)
        if new != own and new:
            self.own[step, attrs] = new
            self.tables = None
        if advanced:
            self.confirmed.add((step, attrs))


class Learner:
    def __init__(self, arm="baby"):
        if arm not in ARMS:
            raise ValueError("Unknown arm " + str(arm))
        self.arm = arm
        self.relations = Relations()
        self.contexts = [Choices()]
        self.belief = [1.0]
        self.current = 0
        self.frozen = False
        self.stats = dict(decisions=0, conflicts=0, stopped=0, new_contexts=0, switches=0,
                          revisions=0)
        self.start(None)

    @property
    def uses_belief(self):
        return self.arm == "baby"

    def start(self, scene):
        if self.arm == "blank" and scene is not None and not self.frozen:
            self.relations, self.contexts = Relations(), [Choices()]
            self.belief, self.current = [1.0], 0
        self.scene = scene
        self.tried = {}      # (target, step, done) -> failed choices
        self.failures = {}   # (target, step, choice) -> incomplete sets at failures
        self.conflict_log = []
        self.written = []    # (step, attrs, mask) stored during the last observation
        if self.uses_belief and not self.frozen and len(self.belief) > 1:
            n = len(self.belief)
            self.belief = [(1 - HAZARD) * b + HAZARD / n for b in self.belief]
            self.current = max(range(n), key=self.belief.__getitem__)

    # ---- acting ----------------------------------------------------------------
    def _needs(self, i, j):
        return self.relations.probability(self.scene.targets[i], self.scene.targets[j])

    def _exhausted(self, i, dials, done):
        return self.tried.get((i, dials[i], done), 0) == ANY

    def _resolve(self, dials, done, i, path):
        if dials[i] == TOP or i in path:
            return None
        others = sorted((j for j in range(len(dials)) if j != i and dials[j] < TOP),
                        key=lambda j: -self._needs(i, j))
        failed = self.tried.get((i, dials[i], done), 0)
        for j in others:
            p = self._needs(i, j)
            # go to a likely prerequisite first; to a merely possible one only after failing
            # While learning, a disputed prerequisite is tested by trying the target first.
            likely = p > 0.5 if self.frozen else p > 0.999
            if likely or (failed == ANY and p > 0) or (failed and p > 0.25):
                found = self._resolve(dials, done, j, path | {i})
                if found is not None:
                    return found
        if failed == ANY:
            for j in others:
                found = self._resolve(dials, done, j, path | {i})
                if found is not None:
                    return found
            return None
        return i

    def choose(self, dials):
        done = tuple(d == TOP for d in dials)
        target = None
        for goal in self.scene.goals:
            target = self._resolve(dials, done, goal, frozenset())
            if target is not None:
                break
        if target is None:
            for i in range(len(dials)):      # nothing planned: try anything not exhausted
                if dials[i] < TOP and not self._exhausted(i, dials, done):
                    target = i
                    break
        if target is None:
            self.stats["stopped"] += 1
            return None
        step, attrs = dials[target], self.scene.targets[target]
        failed = self.tried.get((target, step, done), 0)
        scores = self.contexts[self.current].scores(step, attrs)
        allowed = [b for b in range(4) if not failed >> b & 1]
        if not allowed:
            self.stats["stopped"] += 1
            return None
        best = max(allowed, key=scores.__getitem__)
        self.stats["decisions"] += 1
        sure = []
        for context in self.contexts:
            s = context.scores(step, attrs)
            top = max(range(4), key=s.__getitem__)
            if s[top] > 0.9:
                sure.append(top)
        if len(set(sure)) > 1:
            self.stats["conflicts"] += 1
            self.conflict_log.append((target, step, sure, best, self.current))
        return target, best

    # ---- learning --------------------------------------------------------------
    def observe(self, before, action, advanced):
        self.written = []
        i, choice = action
        step, attrs = before[i], self.scene.targets[i]
        done = tuple(d == TOP for d in before)
        if not advanced:
            self.tried[i, step, done] = self.tried.get((i, step, done), 0) | 1 << choice
        if self.frozen:
            return
        open_pairs = 0
        for j, other in enumerate(self.scene.targets):
            if j != i and before[j] < TOP:
                open_pairs |= pair_bit(attrs, other)
        know = self.contexts[self.current]
        if advanced:
            self.relations.deny(open_pairs)
            for earlier in self.failures.pop((i, step, choice), []):
                self.relations.one_of(earlier & ~open_pairs)
            self._update(step, attrs, choice, True)
            return
        self.failures.setdefault((i, step, choice), []).append(open_pairs)
        # A prerequisite is inferred only when this same choice later succeeds (above): that is
        # exact. A failure counts against the choice only if nothing open could be required.
        free = all(self._needs(i, j) == 0 for j in range(len(before))
                   if j != i and before[j] < TOP)
        if free:
            self._update(step, attrs, choice, False)

    def _update(self, step, attrs, choice, advanced):
        if self.uses_belief and len(self.contexts) > 1:
            weights = [b * c.likelihood(step, attrs, choice, advanced)
                       for b, c in zip(self.belief, self.contexts)]
            total = sum(weights)
            self.belief = [w / total for w in weights]
            best = max(range(len(weights)), key=self.belief.__getitem__)
            if best != self.current:
                self.current = best
                self.stats["switches"] += 1
        know = self.contexts[self.current]
        key = (step, attrs)
        if not know.contradicts(step, attrs, choice, advanced):
            self._record(know, step, attrs, choice, advanced)
            return
        if self.arm in ("baby", "ablated"):
            # Switch to a memory that positively predicted this outcome.
            for index, other in enumerate(self.contexts):
                own = other.own.get(key, ANY)
                if (index != self.current and own != ANY
                        and not other.contradicts(step, attrs, choice, advanced)
                        and (own == 1 << choice) == advanced):
                    self._select(index)
                    self.stats["switches"] += 1
                    self._record(other, step, attrs, choice, advanced)
                    return
            # Otherwise return to a memory of a different world that has never tested this
            # rule. A guess it merely inherited is not evidence against going back to it.
            for index, other in enumerate(self.contexts):
                if (index != self.current and key not in other.confirmed
                        and any(other.own[k] != know.own[k]
                                for k in other.confirmed & know.confirmed)):
                    other.own.pop(key, None)
                    other.tables = None
                    self._select(index)
                    self.stats["switches"] += 1
                    self._record(other, step, attrs, choice, advanced)
                    return
        self.stats["revisions"] += 1
        inherited = key not in know.confirmed
        know_own = {k: v for k, v in know.own.items() if k != key}
        revised = Choices(know_own, know.confirmed - {key})
        # A rule only inherited from elsewhere is corrected in place; one that worked here
        # before means the world is different now.
        if self.arm in ("conventional", "blank") or inherited:
            self.contexts[self.current] = revised
        else:
            revised.confirmed = set()
            self.stats["new_contexts"] += 1
            if len(self.contexts) < MAX_CONTEXTS:
                self.contexts.append(revised)
                self.belief.append(0.0)
                self._select(len(self.contexts) - 1)
            else:
                index = min((i for i in range(MAX_CONTEXTS) if i != self.current),
                            key=self.belief.__getitem__)
                self.contexts[index] = revised
                self._select(index)
        self._record(revised, step, attrs, choice, advanced)

    def _record(self, know, step, attrs, choice, advanced):
        before = know.own.get((step, attrs))
        know.record(step, attrs, choice, advanced)
        after = know.own.get((step, attrs))
        if after is not None and (advanced or after != before):
            self.written.append((step, attrs, after))

    def _select(self, index):
        self.current = index
        self.belief = [0.05 / max(1, len(self.contexts) - 1)] * len(self.contexts)
        self.belief[index] = 0.95 if len(self.contexts) > 1 else 1.0
