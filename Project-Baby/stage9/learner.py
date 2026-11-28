"""Lifetime priors over rule size. The board learner is Stage VIII's, unchanged."""
import numpy as np

from stage4.history_learner import bank
from stage8.learner import LifetimeBoardLearner, size_counts

MECHANISMS = ("change", "memory")
FRESH = (1.0, 1.0, 1.0)
MAX_RUNS = 64
MAX_WORLDS = 4
ESTABLISHED = 30   # boards before a hypothesis can be remembered
DELAY = 10         # a memory lags this many boards behind its hypothesis
SAME_WORLD = 0.1   # largest size-probability difference treated as one world


def shares(counts):
    counts = np.asarray(counts, dtype=float)
    return counts / counts.sum()


def board_evidence(learner):
    """P(answers | size), up to nothing: consistent rules of a size / all of that size."""
    if not len(learner.alive):
        return None
    index = bank()[2][learner.alive].astype(int) - 1
    return np.bincount(index, minlength=3) / size_counts()


class Run:
    """One hypothesis about when the current world began."""
    def __init__(self, counts, weight, world=None):
        self.counts = tuple(counts)
        self.weight = weight
        self.world = world
        self.age = 0
        self.past = (self.counts,)


class ChangePrior:
    """Bayesian online change-point detection, optionally restarting known worlds."""
    def __init__(self, hazard, remember):
        if not 0 < hazard < 1:
            raise ValueError("Hazard must be between 0 and 1")
        self.hazard = float(hazard)
        self.remember = bool(remember)
        self.runs = [Run(FRESH, 1.0)]
        self.worlds = []

    def _candidates(self):
        """Hypotheses for the coming board: those that continue and those that start."""
        h = self.hazard
        old = [(run, (1 - h) * run.weight) for run in self.runs]
        if not self.worlds:
            return old + [(Run(FRESH, 0.0), h)]
        recalled = [(Run(counts, 0.0, i), h / 2 / len(self.worlds))
                    for i, counts in enumerate(self.worlds)]
        return old + [(Run(FRESH, 0.0), h / 2)] + recalled

    def probs(self):
        total = sum(weight * shares(run.counts) for run, weight in self._candidates())
        return total / total.sum()

    def update(self, evidence):
        evidence = np.asarray(evidence, dtype=float)
        if evidence.shape != (3,) or np.any(evidence < 0) or not evidence.sum() > 0:
            raise ValueError("Expected non-negative evidence for three sizes")
        runs = []
        for run, weight in self._candidates():
            joint = shares(run.counts) * evidence
            seen = float(joint.sum())
            advanced = Run((), weight * seen, run.world)
            advanced.counts = tuple(float(c + m) for c, m in zip(run.counts, joint / seen))
            advanced.age = run.age + 1
            if self.remember:
                advanced.past = (run.past + (advanced.counts,))[-(DELAY + 1):]
            else:
                advanced.past = ()
            runs.append(advanced)
        runs.sort(key=lambda run: -run.weight)
        runs = runs[:MAX_RUNS]
        total = sum(run.weight for run in runs)
        for run in runs:
            run.weight /= total
        self.runs = runs
        if self.remember:
            self._consolidate()

    def _consolidate(self):
        run = self.runs[0]
        if run.age < ESTABLISHED:
            return
        snapshot = run.past[0]
        if run.world is None:
            close = [i for i, counts in enumerate(self.worlds)
                     if np.abs(shares(counts) - shares(snapshot)).max() < SAME_WORLD]
            if close:
                run.world = close[0]
            elif len(self.worlds) < MAX_WORLDS:
                run.world = len(self.worlds)
                self.worlds.append(snapshot)
                return
            else:
                run.world = min(range(MAX_WORLDS), key=lambda i: sum(self.worlds[i]))
                self.worlds[run.world] = snapshot
                return
        if sum(snapshot) > sum(self.worlds[run.world]):
            self.worlds[run.world] = snapshot


class Lifetime:
    def __init__(self, mechanism, hazard, threshold):
        if mechanism not in MECHANISMS:
            raise ValueError("Unknown mechanism " + str(mechanism))
        self.threshold = threshold
        self.prior = ChangePrior(hazard, mechanism == "memory")

    def new_board(self):
        return LifetimeBoardLearner(self.prior, self.threshold)

    def finish(self, board_learner):
        evidence = board_evidence(board_learner)
        if evidence is not None:
            self.prior.update(evidence)
