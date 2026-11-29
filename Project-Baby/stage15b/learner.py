"""The Stage XV learner, which now also asks what she may not have discovered.

Where she has no explanation, an unchecked pair is not simply unknown: it may or may not look like
the prerequisites she has proven. She notes the values every proven prerequisite shares in each
signed sum of up to three attributes of the two targets. A pair that breaks any such pattern of one
or two attributes, or more than NEAR of three, does not resemble a prerequisite. If every proven
step is in hand and no unchecked pair resembles one, her level is CLEAR. This is a belief about
what is probably absent: it is never stored as fact and it does not change what she does.

Her confidence is learned from the same success standard her tasks are judged by: solved with at
most SLACK failed actions that were not deliberate tests. When she knows something may be missing
(LOW, PARTIAL) longer tasks are riskier and the Stage XV size trend applies. Otherwise she states
how often such tasks succeeded lately, recent practice counting more.
"""
import numpy as np

from stage11.env import SLACK
from stage12.learner import pair_id
from stage13.learner import SPAN, terms
from stage15.learner import HIGH, LOW, MEDIUM, PARTIAL, Settling

CLEAR = 4          # between PARTIAL and HIGH in meaning; the number is only a label
EVIDENCE = 20      # proven prerequisites needed before their common features mean anything
NEAR = 1           # three-attribute patterns a pair may break and still resemble one
HALF_LIFE = 20     # practice tasks after which an old outcome counts half


class Knowing(Settling):
    def __init__(self, arm="baby"):
        super().__init__(arm)
        self.record[CLEAR] = []
        self.shared = None      # (number of proofs, [sums x values] seen on a proven pair)

    def start(self, scene):
        super().start(scene)
        self.slips = 0          # failed actions that were not deliberate tests

    def observe(self, before, action, advanced):
        testing = self.challenge is not None and self.challenge[0] == action[0]
        self.slips += not advanced and not testing
        super().observe(before, action, advanced)

    # ---- what a proven prerequisite looks like -----------------------------------
    def resembles(self, pairs):
        """For each pair: does it share what every proven prerequisite has in common?"""
        values, parts = terms()
        used = np.flatnonzero(parts <= 3)
        proofs = len(self.relations.yes)
        if self.shared is None or self.shared[0] != proofs:
            seen = np.zeros((len(used), 2 * SPAN + 1), bool)
            proven = values[np.ix_(used, sorted(self.relations.yes))].astype(np.int64) + SPAN
            seen[np.arange(len(used))[:, None], proven] = True
            self.shared = proofs, seen
        asked = values[np.ix_(used, list(pairs))].astype(np.int64) + SPAN
        broken = ~self.shared[1][np.arange(len(used))[:, None], asked]
        simple = parts[used] <= 2
        return ~broken[simple].any(0) & (broken[~simple].sum(0) <= NEAR)

    def nothing_missing(self, scene, plan):
        """No unchecked pair from a needed target looks like a prerequisite."""
        if len(self.relations.yes) < EVIDENCE:
            return False
        targets = scene.targets
        unchecked = [pair_id(targets[i], targets[j]) for i in plan
                     for j in range(len(targets)) if j != i]
        unchecked = [p for p in unchecked
                     if p not in self.relations.yes and p not in self.relations.no]
        return not unchecked or not self.resembles(unchecked).any()

    def level(self, scene):
        level = super().level(scene)
        if level != PARTIAL:       # choices known, at least one step, every step proven
            return level
        return CLEAR if self.nothing_missing(scene, self.believed_plan(scene)) else level

    # ---- stated confidence ---------------------------------------------------------
    def stated(self, level, size):
        if level in (LOW, PARTIAL):
            return super().stated(level, size)
        rows = self.record[level]
        if not rows:
            return 0.5
        weights = [0.5 ** ((len(rows) - 1 - i) / HALF_LIFE) for i in range(len(rows))]
        return sum(w * clean for w, (clean, _) in zip(weights, rows)) / sum(weights)

    def finish(self, level, solved, size):
        """After a training episode."""
        self.learn_calibration(level, solved and self.slips <= SLACK, size)


__all__ = ["Knowing", "CLEAR", "HIGH", "LOW", "MEDIUM", "PARTIAL"]
