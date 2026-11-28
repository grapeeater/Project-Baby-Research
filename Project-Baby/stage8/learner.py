"""Stage V acquisition with a rule-size prior learned from earlier solved boards."""
from functools import lru_cache

import numpy as np

from stage4.history_learner import bank
from stage5.learner import Learner


@lru_cache(maxsize=1)
def size_counts():
    """Number of indexed machines with one, two and three states."""
    return np.bincount(bank()[2], minlength=4)[1:].astype(float)


class SizePrior:
    """Pseudo-counts for sizes 1, 2 and 3. The only thing a lifetime remembers."""
    def __init__(self):
        self.counts = [1.0, 1.0, 1.0]

    def probs(self):
        counts = np.array(self.counts)
        return counts / counts.sum()

    def update(self, posterior_by_size, discount):
        posterior = np.asarray(posterior_by_size, dtype=float)
        if posterior.shape != (3,) or np.any(posterior < 0) or abs(posterior.sum() - 1) > 1e-9:
            raise ValueError("Expected normalised posterior mass for three sizes")
        if not 0 < discount <= 1:
            raise ValueError("Discount must be in (0, 1]")
        self.counts = [1.0 + (count - 1.0) * discount + float(mass)
                       for count, mass in zip(self.counts, posterior)]


class LifetimeBoardLearner(Learner):
    """One board. The size prior is read once, when the board begins."""
    def __init__(self, prior, threshold):
        super().__init__("consistent")
        self.size_probs = prior.probs()
        self.threshold = float(threshold)

    def _weights(self):
        if not len(self.alive):
            return super()._weights()
        index = bank()[2][self.alive].astype(int) - 1
        return self.size_probs[index] / size_counts()[index]

    def choose_query(self, menu, remaining_cost):
        self.verify()
        candidates = sorted((tuple(w) for w in menu if len(w) + 1 <= remaining_cost
                             and tuple(w) not in self.obs), key=lambda w: (len(w), w))
        weights = self._weights()
        total = float(weights.sum())
        confidence = float(weights.max() / total)
        self.last = dict(survivors=len(weights), leading_mass=confidence)
        if len(weights) == 1:
            self.last["mode"] = "one_rule_left"
            return None
        if confidence >= self.threshold:
            self.last["mode"] = "risk_threshold"
            return None
        best = None
        for word in candidates:
            bits = self._bits(word)
            if not bits.any() or bits.all():
                continue
            p = float(weights[bits.astype(bool)].sum()) / total
            value = (2 * p * (1 - p)) / (len(word) + 1)
            if best is None or value > best[0] + 1e-12:
                best = (value, word, p)
        if best is None:
            self.last["mode"] = "no_affordable_disagreement"
            return None
        value, word, probability = best
        self.last.update(mode="disagreement_per_cost", probability_one=probability,
                         disagreement_per_cost=value)
        return word

    def size_posterior(self):
        """Normalised surviving weight per size, or None if the index is exhausted."""
        self.verify()
        if not len(self.alive):
            return None
        index = bank()[2][self.alive].astype(int) - 1
        mass = np.bincount(index, weights=self._weights(), minlength=3)
        return mass / mass.sum()


class Lifetime:
    def __init__(self, threshold, discount):
        self.threshold = threshold
        self.discount = discount
        self.prior = SizePrior()

    def new_board(self):
        return LifetimeBoardLearner(self.prior, self.threshold)

    def finish(self, board_learner):
        posterior = board_learner.size_posterior()
        if posterior is not None:
            self.prior.update(posterior, self.discount)
