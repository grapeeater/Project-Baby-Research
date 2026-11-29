"""Tier 3 explanations: a rule may be any of a few short conditions.

Tiers 1 and 2 (stages XII and XIII) explain prerequisites and locks by at most two conditions that
must all hold. When both have died, this builds explanations of the form
    (c1 and c2 and c3) or (c4 and ...) or ...
where a condition says that a sum or difference of the two targets' values is a number, lies in a
range, or leaves a given remainder. They are built by covering the proven pairs one term at a time,
several times over in different orders; the share of those covers that include a pair is the chance
given to it. As with the other tiers they steer what to try and are never stored as fact.
"""
from itertools import combinations, product

import numpy as np

from stage12.learner import TUPLES, pair_id
from stage13.learner import Tiered

COVERS = 9          # explanations built each time
CONDITIONS = 3      # conditions in one term
TERMS = 14          # terms in one explanation
FEWEST = 6          # proven pairs needed before building any
_ATOMS = None


def atoms():
    """(truth [atoms x 4096] bool, cost of each). Quantities: one value of either target, sums or
    differences of two values, and the difference of the targets' totals."""
    global _ATOMS
    if _ATOMS is None:
        values = np.array([[*TUPLES[i // 64], *TUPLES[i % 64]] for i in range(4096)], np.int16).T
        quantities = []
        for i in range(6):
            quantities.append((values[i], 1.0))
        for i, j in combinations(range(6), 2):
            for sign in (1, -1):
                quantities.append((values[i] + sign * values[j], 2.0))
        quantities.append((values[:3].sum(0) - values[3:].sum(0), 2.0))
        diagonal = np.arange(64) * 65
        seen, rows, cost = set(), [], []
        for quantity, size in quantities:
            low, high = int(quantity.min()), int(quantity.max())
            tests = [(quantity == v, size) for v in range(low, high + 1)]
            tests += [((quantity >= v) & (quantity <= v + w), size + 0.5)
                      for w in (1, 2) for v in range(low, high - w + 1)]
            tests += [(quantity >= v, size + 0.5) for v in range(low + 1, high + 1)]
            tests += [(quantity <= v, size + 0.5) for v in range(low, high)]
            tests += [(quantity % m == r, size + 0.7) for m in (2, 4) for r in range(m)]
            for truth, weight in tests:
                truth = truth.copy()
                truth[diagonal] = False
                key = np.packbits(truth).tobytes()
                if truth.any() and key not in seen:
                    seen.add(key)
                    rows.append(truth)
                    cost.append(weight)
        _ATOMS = np.array(rows), np.array(cost, np.float32)
    return _ATOMS


def atom_bytes():
    return sum(a.nbytes for a in atoms())


def cover(yes, no, seed):
    """One explanation: bool over the 4096 pairs, or None if the proofs cannot be covered."""
    truth, cost = atoms()
    positive, negative = truth[:, yes].astype(np.float32), truth[:, no].astype(np.float32)
    rng = np.random.default_rng(seed)
    left = np.ones(len(yes), bool)
    said = np.zeros(4096, bool)
    for _ in range(TERMS):
        if not left.any():
            return said
        first = rng.choice(np.flatnonzero(left))
        usable = np.flatnonzero(truth[:, yes[first]])
        keep_yes, keep_no = left.copy(), np.ones(len(no), bool)
        term = np.ones(4096, bool)
        for _ in range(CONDITIONS):
            if not keep_no.any():
                break
            hits = positive[usable][:, keep_yes].sum(1)
            false = negative[usable][:, keep_no].sum(1)
            excluded = keep_no.sum() - false
            # favour keeping proofs while shutting out disproven pairs; a little chance, so
            # that different covers explore different readings of the same facts
            score = (hits / keep_yes.sum()) ** 0.7 * excluded / keep_no.sum()
            score = score - 0.004 * cost[usable] + rng.random(len(usable)) * 0.02
            pick = usable[int(np.argmax(score))]
            term &= truth[pick]
            keep_yes &= truth[pick, yes]
            keep_no &= truth[pick, no]
        if keep_no.any():                   # could not shut out every disproven pair
            return None
        said |= term
        left &= ~term[yes]
    return said if not left.any() else None


class Broad(Tiered):
    """Tiered explanations with a third tier of several short conditions."""
    def __init__(self):
        super().__init__()
        self.covers = None          # [covers x 4096] bool
        self.covered = None         # evidence they were built from

    def __getstate__(self):
        return dict(super().__getstate__(), covers=None, covered=None)

    def third(self):
        """Explanations of tier 3, rebuilt when a fact they contradict appears."""
        if len(self.yes) < FEWEST:
            return None
        stamp = len(self.yes), len(self.no)
        if self.covered == stamp:
            return self.covers
        yes = np.array(sorted(self.yes))
        no = np.array(sorted(self.no), np.int64)
        kept = []
        if self.covers is not None:
            for said in self.covers:
                if said[yes].all() and not said[no].any():
                    kept.append(said)
        grown = self.covered is None or stamp[0] != self.covered[0]
        if len(kept) <= COVERS // 2 or grown and len(kept) < COVERS:
            for number in range(len(kept), COVERS):
                made = cover(yes, no, stamp[0] * 1000 + number)
                if made is not None:
                    kept.append(made)
        self.covers = np.array(kept) if kept else None
        self.covered = stamp
        return self.covers

    def simpler_alive(self):
        if self.familiar_alive():
            return True
        built = self.broader()
        return built is not None and bool(len(built[0]))

    def probability(self, target, other):
        if target == other:
            return 0.0
        pair = pair_id(target, other)
        if pair in self.yes or pair in self.no or not self.yes or self.simpler_alive():
            return super().probability(target, other)
        covers = self.third()
        if covers is None:
            return super().probability(target, other)
        return float(min(0.99, max(0.01, covers[:, pair].mean())))

    def tier(self):
        level = super().tier()
        if level or not self.yes:
            return level
        return 3 if self.third() is not None else 0
