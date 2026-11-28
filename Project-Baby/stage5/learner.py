"""Evidence-consistent active inference from paid binary word observations.

An index of small canonical machines accelerates the common case. When paid
answers exclude the whole index, two open-size prefix automata retain those
observations and generalize missing transitions differently. Every hypothesis
used for action or prediction must pass the same public-evidence check.
"""
from functools import lru_cache

import numpy as np

from stage4.history_learner import ALPHABET, bank, bank_bytes, simulate


@lru_cache(maxsize=1)
def shared_bytes():
    """Charge the complete persistent enumerator, including its response index."""
    return bank_bytes()


def prefix_models(observed):
    prefixes = {()}
    for word in observed:
        prefixes.update(word[:end] for end in range(1, len(word) + 1))
    ordered = sorted(prefixes, key=lambda word: (len(word), word))
    ids = {word: i for i, word in enumerate(ordered)}
    machines = []
    for history_backoff in (False, True):
        rows, outputs = [], []
        for word in ordered:
            if history_backoff:
                labels = (observed[word[i:]] for i in range(len(word) + 1) if word[i:] in observed)
            else:
                labels = (observed[word[:i]] for i in reversed(range(len(word) + 1))
                          if word[:i] in observed)
            outputs.append(next(labels, 0))
            row = []
            for button in ALPHABET:
                extension = word + (button,)
                if extension in ids:
                    row.append(ids[extension])
                elif history_backoff:
                    row.append(next(ids[extension[i:]] for i in range(1, len(extension) + 1)
                                    if extension[i:] in ids))
                else:
                    row.append(0)
            rows.append(tuple(row))
        machine = (tuple(rows), tuple(outputs))
        if machine not in machines:
            machines.append(machine)
    return tuple(machines)


def indexed_bits(word, alive):
    transitions, labels, _, readings, menu, _ = bank()
    if word in menu:
        return readings[menu[word], alive]
    state = np.zeros(len(alive), dtype=np.uint8)
    for button in word:
        state = transitions[alive, state, button]
    return labels[alive, state]


class Learner:
    def __init__(self, method="consistent"):
        if method != "consistent":
            raise ValueError(f"Unknown inference method {method}")
        self.method = method
        self.obs = {}
        self.alive = np.arange(len(bank()[2]), dtype=np.int32)
        self.fallback = ()
        self.verified = False
        self.memo = {}
        self.last = {}

    def __setstate__(self, state):
        self.__dict__.update(state)
        self.alive = self.alive.copy()
        self.verified = False

    def verify(self):
        """Replay all paid observations against the complete decision committee."""
        if self.verified:
            return
        if not len(self.alive) and not self.fallback:
            raise ValueError("Empty decision committee")
        for word, bit in self.obs.items():
            if len(self.alive) and np.any(indexed_bits(word, self.alive) != bit):
                raise ValueError("Indexed candidate contradicts purchased evidence")
            if any(simulate(machine, word) != bit for machine in self.fallback):
                raise ValueError("Prefix candidate contradicts purchased evidence")
        self.verified = True

    def observe(self, word, bit):
        word = tuple(word)
        if word in self.obs or bit not in (0, 1) or any(a not in ALPHABET for a in word):
            raise ValueError("Expected a new alphabet word and one binary outcome")
        self.obs[word] = int(bit)
        if len(self.alive):
            self.alive = self.alive[indexed_bits(word, self.alive) == bit]
        if not len(self.alive):
            self.fallback = prefix_models(self.obs)
        self.memo.clear()
        self.verified = False

    def _weights(self):
        if not len(self.alive):
            return np.ones(len(self.fallback))
        _, _, sizes, _, _, prior = bank()
        counts_prior = prior[sizes[self.alive]]
        # A bit of description cost for each additional state. Inside each
        # size class every distinct reachable minimal machine is equiprobable.
        return np.ldexp(counts_prior, -sizes[self.alive].astype(int))

    def _bits(self, word):
        if len(self.alive):
            return indexed_bits(word, self.alive)
        return np.array([simulate(machine, word) for machine in self.fallback], dtype=np.uint8)

    def choose_query(self, menu, remaining_cost):
        self.verify()
        candidates = sorted((tuple(w) for w in menu if len(w) + 1 <= remaining_cost
                             and tuple(w) not in self.obs), key=lambda w: (len(w), w))
        weights = self._weights()
        total = float(weights.sum())
        confidence = float(weights.max() / total)
        self.last = dict(survivors=len(weights), leading_mass=confidence)
        # While alternatives retain more than 1% of the modeled probability
        # keep looking for observable disagreement. This is a modeled risk
        # tolerance, not a certificate about machines outside the committee.
        if confidence >= .99:
            self.last["mode"] = "risk_threshold"
            return None
        best = None
        for word in candidates:
            bits = self._bits(word)
            if not bits.any() or bits.all():
                continue
            p = float(weights[bits.astype(bool)].sum()) / total
            # Probability that two independent posterior explanations disagree.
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

    def predict(self, word):
        self.verify()
        word = tuple(word)
        if word not in self.memo:
            bits = self._bits(word)
            if len(bits) == 1:
                answer = int(bits[0])
            elif bits.all() or not bits.any():
                answer = int(bits[0])
            else:
                weights = self._weights()
                answer = int(float(weights[bits.astype(bool)].sum()) > float(weights.sum()) / 2)
            if len(self.memo) >= 512:
                self.memo.clear()
            self.memo[word] = answer
        return self.memo[word]

    def learned_state(self):
        self.verify()
        return dict(method=self.method, evidence=[[list(w), b] for w, b in self.obs.items()],
                    surviving_ids=self.alive.tolist(), fallback_machines=self.fallback)

    def public_report(self):
        self.verify()
        return dict(method=self.method, queries=len(self.obs), cost=sum(len(w) + 1 for w in self.obs),
                    survivors=len(self.alive) + len(self.fallback),
                    fallback_states=[len(machine[1]) for machine in self.fallback],
                    verified_observations=len(self.obs))
