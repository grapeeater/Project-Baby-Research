"""Builds explanations from evidence, and stores as fact only what an action has shown.

Established (facts): "u is not required by t" (t advanced while u was open), "at least one of
these is required" (a choice that failed later worked after they were completed), and a choice
rule for (dial step, attributes) from an advance, or a failure while provably unblocked.

Everything else is a hypothesis: prerequisite explanations are conjunctions built from
arithmetic comparisons of the two targets, constructed to fit the facts, rebuilt in a wider
form when they all fail; choice explanations are a table over some attributes plus an
arithmetic offset. Hypotheses steer what to try. They never rule anything out.
"""
from itertools import combinations, product

import numpy as np

ARMS = ("baby", "blank", "conventional")
TOP = 2
ANY = 15
MAX_CONTEXTS = 4
MAX_PAIRS = 60_000
TUPLES = tuple(product(range(4), repeat=3))
INDEX = {t: i for i, t in enumerate(TUPLES)}


def pair_id(target, other):
    return INDEX[target] * 64 + INDEX[other]


# ---- the language explanations are built from ----------------------------------------
_LIBRARY = None


def library():
    """Every distinct comparison `sum of +-attributes == c` (plain or mod 4) over all pairs,
    plus the earlier stages' forms: ordering on an attribute and how many attributes differ.

    Returns (packed truth table [literals x 4096], complexity of each literal)."""
    global _LIBRARY
    if _LIBRARY is None:
        values = np.array([[*TUPLES[i // 64], *TUPLES[i % 64]] for i in range(4096)], np.int8).T
        coefficients = np.array([c for c in product((-1, 0, 1), repeat=6) if any(c)], np.int8)
        sums = coefficients.astype(np.int16) @ values.astype(np.int16)
        diagonal = np.arange(64) * 65
        seen, rows, cost = {}, [], []
        order = np.argsort((coefficients != 0).sum(1), kind="stable")
        earlier = [values[k] > values[k + 3] for k in range(3)]
        earlier += [values[k] < values[k + 3] for k in range(3)]
        differ = sum((values[k] != values[k + 3]).astype(np.int8) for k in range(3))
        earlier += [differ == n for n in (1, 2, 3)]
        groups = [(earlier, 1)]
        for k in order:
            row = sums[k]
            tests = [(row == v) for v in range(int(row.min()), int(row.max()) + 1)]
            tests += [(row % 4 == v) for v in range(4)]
            groups.append((tests, int((coefficients[k] != 0).sum())))
        for tests, complexity in groups:
            for truth in tests:
                truth = truth.copy()
                truth[diagonal] = False
                if not truth.any():
                    continue
                key = np.packbits(truth).tobytes()
                if key not in seen:
                    seen[key] = True
                    rows.append(np.frombuffer(key, np.uint8))
                    cost.append(complexity)
        _LIBRARY = (np.stack(rows), np.array(cost, np.uint8))
    return _LIBRARY


def library_bytes():
    return sum(a.nbytes for a in library())


def column(pairs):
    """Truth of every literal on the given pairs: bool [literals, len(pairs)]."""
    packed = library()[0]
    pairs = np.asarray(pairs, np.int64)
    return (packed[:, pairs >> 3] >> (7 - (pairs & 7))) & 1 > 0


# lookup explanations (the Toddler form): required-ness decided by (target attr a, other attr b)
CELLS = np.array([[[TUPLES[i // 64][a] * 4 + TUPLES[i % 64][b] for i in range(4096)]
                   for a in range(3) for b in range(3)]])[0]


class Relations:
    """Facts about prerequisites, and the explanations currently consistent with them."""
    def __init__(self):
        self.no = set()
        self.yes = set()
        self.some = []          # frozensets: at least one member is required
        self.clear()
        self.dead_at = -1       # proofs held when construction last found nothing
        self.built = 0          # times a set of explanations was constructed
        self.widest = 0         # largest conjunction ever needed

    def clear(self):
        self.parts = None       # [hypotheses x 3] literal ids, -1 where unused
        self.weight = None
        self.cache = {}
        self.stale = True
        self.tables = None

    def __getstate__(self):     # hypotheses are rebuilt from the facts
        return dict(no=self.no, yes=self.yes, some=self.some, built=self.built,
                    widest=self.widest, parts=None, weight=None, cache={}, stale=True,
                    dead_at=-1, tables=None)

    def deny(self, pairs):
        new = set(pairs) - self.no - self.yes
        if new:
            self.no |= new
            self.cache, self.stale, self.tables = {}, True, None
            self._settle()

    def one_of(self, pairs):
        group = frozenset(pairs) - self.no
        if group and not group & self.yes:
            self.some.append(group)
            self._settle()
            self.cache, self.stale, self.tables = {}, True, None

    def _settle(self):
        rest = []
        for group in self.some:
            group = group - self.no
            if not group or group & self.yes:
                continue
            if len(group) == 1:
                self.yes |= group
                self.stale = True
            else:
                rest.append(group)
        self.some = rest[-100:]

    # ---- construction ----------------------------------------------------------------
    def _consistent(self, parts):
        """Which conjunctions agree with every fact."""
        keep = np.ones(len(parts), bool)
        facts = [(sorted(self.yes), True), (sorted(self.no), False)]
        for pairs, wanted in facts:
            if not pairs:
                continue
            truth = column(pairs)
            for start in range(0, len(pairs), 64):
                block = np.ones((len(parts), len(pairs[start:start + 64])), bool)
                for slot in range(3):
                    used = parts[:, slot] >= 0
                    block[used] &= truth[parts[used, slot], start:start + 64]
                keep &= block.all(1) if wanted else ~block.any(1)
        for group in self.some:
            truth = column(sorted(group))
            any_true = np.zeros(len(parts), bool)
            for j in range(truth.shape[1]):
                holds = np.ones(len(parts), bool)
                for slot in range(3):
                    used = parts[:, slot] >= 0
                    holds[used] &= truth[parts[used, slot], j]
                any_true |= holds
            keep &= any_true
        return keep

    def _construct(self):
        """Fit conjunctions to the proven prerequisites, widening only when needed."""
        yes, no = sorted(self.yes), sorted(self.no)
        cost = library()[1]
        positive = column(yes)
        covering = np.flatnonzero(positive.all(1))       # a conjunct holds on every proof
        negative = column(no)[covering] if no else np.zeros((len(covering), 0), bool)
        order = np.lexsort((negative.sum(1), cost[covering]))
        covering, negative = covering[order], negative[order]
        single = covering[~negative.any(1)] if no else covering
        found = [(int(i), -1, -1) for i in single[:MAX_PAIRS]]
        width = 1
        top = covering[:1500]
        if len(top) > 1:
            matrix = negative[:1500].astype(np.float32)
            a, b = np.nonzero(np.triu(matrix @ matrix.T == 0, 1))
            if len(a):
                simplicity = cost[top[a]].astype(int) + cost[top[b]]
                keep = np.argsort(simplicity, kind="stable")[:MAX_PAIRS]
                found += [(int(top[i]), int(top[j]), -1) for i, j in zip(a[keep], b[keep])]
                width = 2
        if not found and len(covering) > 2:              # three-part explanations
            narrow, matrix = covering[:300], negative[:300]
            for i, j in combinations(range(len(narrow)), 2):
                left = np.flatnonzero(matrix[i] & matrix[j])
                for k in np.flatnonzero(~matrix[j + 1:, left].any(1))[:5]:
                    found.append((int(narrow[i]), int(narrow[j]), int(narrow[j + 1 + k])))
                if len(found) >= 5000:
                    break
            width = 3
        parts = np.array(found, np.int32).reshape(-1, 3)
        if len(parts) and self.some:
            parts = parts[self._consistent(parts)]
        self.built += 1
        self.widest = max(self.widest, width if len(parts) else 0)
        return parts

    def hypotheses(self):
        if self.stale:
            self.stale = False
            if not self.yes:
                self.parts = np.zeros((0, 3), np.int32)
            else:
                if self.parts is not None and len(self.parts):
                    self.parts = self.parts[self._consistent(self.parts)]
                if self.parts is None or not len(self.parts):
                    if len(self.yes) != self.dead_at:    # new proof: construct again
                        self.parts = self._construct()
                        self.dead_at = -1 if len(self.parts) else len(self.yes)
                    else:
                        self.parts = np.zeros((0, 3), np.int32)
            if len(self.parts):
                cost = library()[1]
                used = self.parts >= 0
                size = np.where(used, cost[np.clip(self.parts, 0, None)], 0).sum(1)
                self.weight = np.exp(-1.0 * size - 1.5 * used.sum(1))
        return self.parts

    def lookups(self):
        """[(cells, cells shown required, cells shown not required)] still possible."""
        if self.tables is None:
            self.tables = []
            yes = np.fromiter(self.yes, np.int64, len(self.yes))
            no = np.fromiter(self.no, np.int64, len(self.no))
            for cells in CELLS:
                good = np.zeros(16, bool)
                bad = np.zeros(16, bool)
                good[cells[yes]] = True
                bad[cells[no]] = True
                if not (good & bad).any() and all(
                        any(not bad[cells[p]] for p in group) for group in self.some):
                    self.tables.append((cells, good, bad))
        return self.tables

    def probability(self, target, other):
        """1 and 0 are returned only for facts; explanations stay strictly between."""
        if target == other:
            return 0.0
        pair = pair_id(target, other)
        if pair in self.yes:
            return 1.0
        if pair in self.no:
            return 0.0
        value = self.cache.get(pair)
        if value is None or self.stale:
            parts = self.hypotheses()
            votes = []
            if len(parts):
                truth = column([pair])[:, 0]
                holds = np.where(parts >= 0, truth[np.clip(parts, 0, None)], True).all(1)
                votes.append((float(self.weight[holds].sum() / self.weight.sum()), 0.7))
            if self.yes:
                open_ = [1.0 if good[c[pair]] else 0.0 if bad[c[pair]] else 0.15
                         for c, good, bad in self.lookups()]
                if open_:
                    votes.append((sum(open_) / len(open_), 0.3))
            share = (sum(v * w for v, w in votes) / sum(w for _, w in votes)) if votes else 0.05
            value = self.cache[pair] = min(0.99, max(0.01, share))
        return value


# ---- choice explanations: right = table[key] + offset (mod 4) -------------------------
KEYS = ((), (0,), (1,), (2,), (0, 1), (0, 2), (1, 2), (0, 1, 2))
OFFSETS = np.array(list(product(range(4), repeat=3)), np.int64)
ATTRS = np.array(TUPLES, np.int64)
SHIFT = (OFFSETS @ ATTRS.T) % 4                          # [offset, tuple]
KEYID = np.array([np.unique([[t[i] for i in k] or [0] for t in TUPLES], axis=0,
                            return_inverse=True)[1].ravel() for k in KEYS])
KEYCOST = np.array([{0: 0, 1: 1, 2: 3, 3: 8}[len(k)] for k in KEYS])
OFFCOST = (OFFSETS != 0).sum(1)
# rotate a 4-bit choice mask down by s
ROTATE = np.array([[sum(1 << ((b - s) % 4) for b in range(4) if m >> b & 1)
                    for s in range(4)] for m in range(16)], np.int64)


# conditional explanations, built only when every simple one has died:
# right = offset(attrs) + base + step_up * [condition]   (mod 4)
CONDITIONS = np.array([ATTRS[:, k] == v for k in range(3) for v in range(4)]
                      + [ATTRS[:, i] == ATTRS[:, j] for i, j in ((0, 1), (0, 2), (1, 2))])
CONDITIONAL = np.array([(SHIFT[o] + base + delta * CONDITIONS[c]) % 4
                        for o in range(len(OFFSETS)) for c in range(len(CONDITIONS))
                        for base in range(4) for delta in (1, 2, 3)], np.int8)
CONDITIONAL_COST = np.array([OFFCOST[o] + (1 if c < 12 else 0)
                             for o in range(len(OFFSETS)) for c in range(len(CONDITIONS))
                             for base in range(4) for delta in (1, 2, 3)])


class Choices:
    """One context. `own`: shown by actions in this world. `hints`: carried over from another
    world and not yet shown here. Hints only change what is tried first."""
    def __init__(self, hints=None):
        self.own = {}
        self.hints = dict(hints or {})
        self.table = None

    def __getstate__(self):
        return dict(own=self.own, hints=self.hints, table=None)

    def _fit(self):
        """Scores [step, tuple, choice] from every explanation consistent with the facts."""
        self.table = np.full((TOP, 64, 4), 0.25)
        # With little evidence from this world, inherited rules help guess the pattern.
        facts = self.own if len(self.own) >= 12 else {**self.hints, **self.own}
        for step in range(TOP):
            seen = [(INDEX[a], m) for (s, a), m in facts.items() if s == step]
            if not seen:
                continue
            index = np.array([i for i, _ in seen])
            masks = np.array([m for _, m in seen])
            rotated = ROTATE[masks[None, :], SHIFT[:, index]]      # [offset, facts]
            total = np.zeros((64, 4))
            simple = 0
            for k, keys in enumerate(KEYID):
                cells = np.full((len(OFFSETS), keys.max() + 1), ANY)
                known = keys[index]
                for cell in np.unique(known):
                    cells[:, cell] = np.bitwise_and.reduce(rotated[:, known == cell], axis=1)
                alive = np.flatnonzero((cells != 0).all(1))
                if not len(alive):
                    continue
                simple += len(KEYS[k]) <= 1
                weight = np.exp(-1.2 * (OFFCOST[alive] + KEYCOST[k]))
                allowed = cells[alive][:, keys]                     # [alive, tuple]
                informed = np.isin(keys, known)
                bits = (allowed[:, :, None] >> np.arange(4)) & 1   # in rotated space
                bits = bits / bits.sum(2, keepdims=True)
                shift = SHIFT[alive]                                # [alive, tuple]
                back = (np.arange(4)[None, None, :] - shift[:, :, None]) % 4
                actual = np.take_along_axis(bits, back, axis=2)
                total += np.einsum("a,atc->tc", weight, actual) * np.where(informed, 1.0, 0.05)[:, None]
            if not simple:
                fits = np.flatnonzero(((masks[None, :] >> CONDITIONAL[:, index]) & 1).all(1))
                if len(fits):
                    weight = np.exp(-1.2 * CONDITIONAL_COST[fits])
                    guess = CONDITIONAL[fits]                       # [fits, tuple]
                    for b in range(4):
                        total[:, b] += weight @ (guess == b)
            norm = total.sum(1, keepdims=True)
            self.table[step] = np.where(norm > 0, total / np.maximum(norm, 1e-300), 0.25)

    def scores(self, step, attrs):
        own = self.own.get((step, attrs), ANY)
        if not own & (own - 1):
            return [1.0 if own >> b & 1 else 0.0 for b in range(4)]
        if self.table is None:
            self._fit()
        hint = self.hints.get((step, attrs), 0)
        raw = [(float(self.table[step, INDEX[attrs], b]) + 1e-6
                + (3.0 / hint.bit_count() if hint >> b & 1 else 0.0)) if own >> b & 1 else 0.0
               for b in range(4)]
        norm = sum(raw)
        return [v / norm for v in raw]

    def record(self, key, choice, advanced):
        own = self.own.get(key, ANY)
        new = 1 << choice if advanced else own & ~(1 << choice)
        self.hints.pop(key, None)
        if new and new != own:
            self.own[key] = new
            self.table = None


class Learner:
    def __init__(self, arm="baby"):
        if arm not in ARMS:
            raise ValueError("Unknown arm " + str(arm))
        self.arm = arm
        self.relations = Relations()
        self.contexts = [Choices()]
        self.current = 0
        self.frozen = False
        self.stats = dict(decisions=0, conflicts=0, stopped=0, new_contexts=0, switches=0,
                          revisions=0)
        self.start(None)

    def start(self, scene):
        if self.arm == "blank" and scene is not None and not self.frozen:
            self.relations, self.contexts, self.current = Relations(), [Choices()], 0
        self.scene = scene
        self.tried = {}
        self.failures = {}
        self.conflict_log = []
        self.written = []

    # ---- acting ----------------------------------------------------------------
    def _needs(self, i, j):
        return self.relations.probability(self.scene.targets[i], self.scene.targets[j])

    def _resolve(self, dials, done, i, path):
        if dials[i] == TOP or i in path:
            return None
        failed = self.tried.get((i, dials[i], done), 0)
        if dials[i] > 0:                       # it has advanced, so nothing blocks it
            return i if failed != ANY else None
        others = sorted((j for j in range(len(dials)) if j != i and dials[j] < TOP),
                        key=lambda j: -self._needs(i, j))
        for j in others:
            p = self._needs(i, j)
            likely = p > 0.5 if self.frozen else p >= 0.97
            if likely or (failed and p > 0.25) or (failed == ANY and p > 0):
                found = self._resolve(dials, done, j, path | {i})
                if found is not None:
                    return found
        return i if failed != ANY else None

    def choose(self, dials):
        done = tuple(d == TOP for d in dials)
        target = None
        for goal in self.scene.goals:
            target = self._resolve(dials, done, goal, frozenset())
            if target is not None:
                break
        if target is None:
            target = next((i for i, d in enumerate(dials)
                           if d < TOP and self.tried.get((i, d, done), 0) != ANY), None)
        if target is None:
            self.stats["stopped"] += 1
            return None
        step, attrs = dials[target], self.scene.targets[target]
        failed = self.tried.get((target, step, done), 0)
        scores = self.contexts[self.current].scores(step, attrs)
        best = max((b for b in range(4) if not failed >> b & 1), key=scores.__getitem__)
        self.stats["decisions"] += 1
        known = {context.own.get((step, attrs), ANY) for context in self.contexts}
        known = {m for m in known if not m & (m - 1)}
        if len(known) > 1:
            self.stats["conflicts"] += 1
            self.conflict_log.append((target, step, sorted(known), best, self.current))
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
        open_pairs = {pair_id(attrs, other) for j, other in enumerate(self.scene.targets)
                      if j != i and before[j] < TOP}
        if advanced:
            self.relations.deny(open_pairs)
            for earlier in self.failures.pop((i, step, choice), []):
                self.relations.one_of(earlier - open_pairs)
            self._update((step, attrs), choice, True)
            return
        self.failures.setdefault((i, step, choice), []).append(open_pairs)
        # Unblocked only if shown: it advanced before in this episode, or every open
        # target is a proven non-prerequisite. A hypothesis is never enough.
        if step > 0 or open_pairs <= self.relations.no:
            self._update((step, attrs), choice, False)

    def _record(self, context, key, choice, advanced):
        before = context.own.get(key)
        context.record(key, choice, advanced)
        if context.own.get(key) is not None and (advanced or context.own.get(key) != before):
            self.written.append((*key, context.own[key]))

    def _update(self, key, choice, advanced):
        know = self.contexts[self.current]
        own = know.own.get(key, ANY)
        contradiction = (advanced and not own >> choice & 1) or (not advanced and own == 1 << choice)
        if not contradiction:
            self._record(know, key, choice, advanced)
            return
        if self.arm == "baby":
            only = 1 << choice
            remembered = [i for i in range(len(self.contexts)) if i != self.current]
            # a memory that has shown this very outcome
            positive = [i for i in remembered if key in self.contexts[i].own
                        and (self.contexts[i].own[key] == only if advanced
                             else not self.contexts[i].own[key] & only)]
            # else a memory of a different world that has not tested this rule
            untested = [i for i in remembered if key not in self.contexts[i].own
                        and any(self.contexts[i].own[k] != know.own[k]
                                for k in self.contexts[i].own.keys() & know.own.keys())]
            for index in positive + untested:
                self.current = index
                self.stats["switches"] += 1
                self._record(self.contexts[index], key, choice, advanced)
                return
        self.stats["revisions"] += 1
        if self.arm != "baby":                      # one memory: drop the rule and go on
            know.own.pop(key)
            know.table = None
            self._record(know, key, choice, advanced)
            return
        carried = {k: v for k, v in {**know.hints, **know.own}.items() if k != key}
        revised = Choices(carried)
        self.stats["new_contexts"] += 1
        if len(self.contexts) < MAX_CONTEXTS:
            self.contexts.append(revised)
            self.current = len(self.contexts) - 1
        else:
            self.current = min((i for i in range(MAX_CONTEXTS) if i != self.current),
                               key=lambda i: len(self.contexts[i].own))
            self.contexts[self.current] = revised
        self._record(revised, key, choice, advanced)
