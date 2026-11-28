"""Tiered explanations. Tier 1 is Stage XII, unchanged. Tier 2 is built only when every tier-1
explanation has died: a quantity (sums and differences of the two targets' attributes) together
with the set of its values that count, induced from proven pairs. No comparison is supplied:
equal, one lower, greater than, a range or a residue class are whatever the evidence shows.
"""
from itertools import product

import numpy as np

from stage12.learner import Choices, Learner as Stage12, Relations, TUPLES, pair_id

KEEP = 300          # tier-2 explanations retained
TOP_LITERALS = 1200
SPAN = 18           # a signed sum of six values 0..3 lies in -18..18
_TERMS = None


def terms():
    """Values of every distinct signed sum on every ordered pair, and its number of parts."""
    global _TERMS
    if _TERMS is None:
        values = np.array([[*TUPLES[i // 64], *TUPLES[i % 64]] for i in range(4096)], np.int16).T
        coefficients = [c for c in product((-1, 0, 1), repeat=6)
                        if any(c) and next(x for x in c if x) > 0]     # e and -e are one quantity
        matrix = np.array(coefficients, np.int16)
        _TERMS = ((matrix @ values).astype(np.int8), (matrix != 0).sum(1).astype(np.int8))
    return _TERMS


def term_bytes():
    return sum(a.nbytes for a in terms())


# forms of "which values count", with their description cost
INTERVAL, SET, RESIDUE = 0, 1, 2
FORM_COST = np.array([0.0, 1.5, 0.7])


def induce(yes, no):
    """Explanations (up to two quantity-value literals) true of every pair in `yes` and of none
    in `no`. Returns (literals, acceptance tables, weights); arrays are empty if none fits."""
    values, parts = terms()
    yes, no = np.asarray(yes), np.asarray(no, np.int64)
    positive = values[:, yes].astype(np.int64)
    negative = values[:, no].astype(np.int64)
    n = len(values)
    rows = np.arange(n)[:, None]
    # accept[form][term, v+SPAN]: does value v count?
    accept = np.zeros((3, n, 2 * SPAN + 1), bool)
    seen = np.zeros((n, 2 * SPAN + 1), bool)
    seen[rows, positive + SPAN] = True
    accept[SET] = seen
    line = np.arange(-SPAN, SPAN + 1)
    low, high = positive.min(1), positive.max(1)
    accept[INTERVAL] = (line >= low[:, None]) & (line <= high[:, None])
    residues = np.zeros((n, 4), bool)
    residues[rows, positive % 4] = True
    accept[RESIDUE] = residues[:, line % 4]
    table = accept.reshape(3 * n, -1)
    holds = np.take_along_axis(table, np.tile(negative, (3, 1)) + SPAN, axis=1)   # on negatives
    cost = np.concatenate([parts + FORM_COST[f] for f in range(3)])
    useful = np.flatnonzero(~holds.all(1))
    order = useful[np.lexsort((holds[useful].sum(1), cost[useful]))]
    found, weights = [], []
    for i in order[~holds[order].any(1)][:KEEP]:
        found.append((i, -1))
        weights.append(cost[i])
    top = order[:TOP_LITERALS]
    matrix = holds[top].astype(np.float32)
    a, b = np.nonzero(np.triu(matrix @ matrix.T == 0, 1))
    if len(a):
        total = cost[top[a]] + cost[top[b]] + 1.0
        for k in np.argsort(total, kind="stable")[:KEEP]:
            found.append((top[a[k]], top[b[k]]))
            weights.append(total[k])
    if not found:
        return np.zeros((0, 2), np.int64), np.zeros((0, 2, 2 * SPAN + 1), bool), np.zeros(0)
    order = np.argsort(weights, kind="stable")[:KEEP]
    literals = np.array(found, np.int64)[order]
    weights = np.array(weights)[order]
    tables = np.ones((len(literals), 2, 2 * SPAN + 1), bool)
    negative_ok = {}
    for h, (i, j) in enumerate(literals):
        for slot, lit in enumerate((i, j)):
            if lit < 0:
                continue
            tables[h, slot] = table[lit]
            form, term = divmod(int(lit), n)
            if form != INTERVAL:
                continue
            # an interval stays open on a side where no counter-example (that the other
            # literal admits) lies beyond it
            other = (j, i)[slot]
            if other < 0:
                admitted = np.arange(len(no))
            else:
                if other not in negative_ok:
                    negative_ok[other] = np.flatnonzero(holds[other])
                admitted = negative_ok[other]
            against = negative[term][admitted]
            if not (against > high[term]).any():
                tables[h, slot, high[term] + SPAN:] = True
            if not (against < low[term]).any():
                tables[h, slot, :low[term] + SPAN + 1] = True
    return literals, tables, np.exp(-(weights - weights.min()))


def vote(literals, tables, weights, pairs):
    """Share of weighted explanations calling each pair required."""
    values = terms()[0]
    n = len(values)
    pairs = np.asarray(pairs, np.int64)
    holds = np.ones((len(literals), len(pairs)), bool)
    for slot in range(2):
        used = np.flatnonzero(literals[:, slot] >= 0)
        v = values[literals[used, slot] % n][:, pairs].astype(np.int64) + SPAN
        holds[used] &= np.take_along_axis(tables[used, slot], v, axis=1)
    return weights @ holds / weights.sum()


class Tiered(Relations):
    def __init__(self):
        super().__init__()
        self.generic = None
        self.stamp = None       # evidence the generic explanations were built from
        self.deepened = 0

    def __getstate__(self):
        return dict(super().__getstate__(), generic=None, stamp=None, deepened=self.deepened)

    def familiar_alive(self):
        return bool(len(self.hypotheses())) or bool(self.yes and self.lookups())

    def broader(self):
        """Tier 2, rebuilt whenever the facts it rests on change enough to matter."""
        if not self.yes:
            return None
        if self.generic is not None and len(self.generic[0]):
            literals, tables, weights = self.generic
            if self.stamp != (len(self.yes), len(self.no)):
                yes, no = np.array(sorted(self.yes)), np.array(sorted(self.no))
                keep = (vote_each(literals, tables, yes).all(1)
                        & ~vote_each(literals, tables, no).any(1))
                if keep.sum() >= 20:
                    self.generic = literals[keep], tables[keep], weights[keep]
                    self.stamp = (len(self.yes), len(self.no))
                else:
                    self.generic = None
            if self.generic is not None:
                return self.generic
        stamp = (len(self.yes), len(self.no))
        if self.generic is None or self.stamp is None or stamp[0] != self.stamp[0]:
            self.generic = induce(sorted(self.yes), sorted(self.no))
            self.stamp = stamp
            self.deepened += 1
        return self.generic

    def probability(self, target, other):
        if target == other:
            return 0.0
        pair = pair_id(target, other)
        if pair in self.yes:
            return 1.0
        if pair in self.no:
            return 0.0
        if self.familiar_alive() or not self.yes:
            return super().probability(target, other)
        value = self.cache.get(("broad", pair))
        if value is None:
            built = self.broader()
            share = (float(vote(*built, [pair])[0]) if built is not None and len(built[0])
                     else 0.05)
            value = self.cache["broad", pair] = min(0.99, max(0.01, share))
        return value

    def tier(self):
        """1: a familiar explanation fits. 2: only a constructed one. 0: nothing fits."""
        if not self.yes:
            return 0
        if self.familiar_alive():
            return 1
        built = self.broader()
        return 2 if built is not None and len(built[0]) else 0


def vote_each(literals, tables, pairs):
    values = terms()[0]
    n = len(values)
    pairs = np.asarray(pairs, np.int64)
    holds = np.ones((len(literals), len(pairs)), bool)
    for slot in range(2):
        used = np.flatnonzero(literals[:, slot] >= 0)
        v = values[literals[used, slot] % n][:, pairs].astype(np.int64) + SPAN
        holds[used] &= np.take_along_axis(tables[used, slot], v, axis=1)
    return holds


class Learner(Stage12):
    """Stage XII acting and memory, tiered prerequisite explanations, and a stated confidence."""
    def __init__(self, arm="baby"):
        super().__init__(arm)
        self.relations = Tiered()

    def start(self, scene):
        super().start(scene)
        if self.arm == "blank" and scene is not None and not self.frozen:
            self.relations = Tiered()

    def confident(self, scene):
        """Said before acting. True only if an explanation exists (or facts cover the scene),
        the explanations agree on every pair here, and each choice needed is clearly known."""
        context = self.contexts[self.current]
        explained = self.relations.tier() > 0
        targets = scene.targets
        for t in targets:
            for u in targets:
                if t == u:
                    continue
                pair = pair_id(t, u)
                if pair in self.relations.yes or pair in self.relations.no:
                    continue
                p = self.relations.probability(t, u)
                if not explained or 0.1 < p < 0.9:
                    return False
        needed, stack = set(scene.goals), list(scene.goals)
        while stack:
            i = stack.pop()
            for j in range(len(targets)):
                if j not in needed and j != i and \
                        self.relations.probability(targets[i], targets[j]) > 0.5:
                    needed.add(j)
                    stack.append(j)
        return all(max(context.scores(step, targets[i])) >= 0.9
                   for i in needed for step in (0, 1))
