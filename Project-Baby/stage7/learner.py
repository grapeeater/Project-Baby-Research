"""Evidence-consistent active inference from paid binary word observations.

An index of small canonical machines accelerates the common case. When paid
answers exclude the whole index, two open-size prefix automata retain those
observations and generalize missing transitions differently. Every hypothesis
used for action or prediction must pass the same public-evidence check.
"""
from functools import lru_cache

import numpy as np

from stage4.history_learner import ALPHABET, bank, bank_bytes, bit_entropy, simulate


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


def _mask(bits):
    return int.from_bytes(np.packbits(bits, bitorder="little").tobytes(), "little")


class _CostTree:
    """One-step rollout of a full acquisition tree; exact for small committees."""
    def __init__(self, rows, candidates, weights):
        self.full = (1 << len(weights)) - 1
        self.rows = [(w, _mask(row), len(w) + 1) for row, w in zip(rows, candidates, strict=True)]
        self.classes = [(_mask(weights == v), float(v)) for v in np.unique(weights)]
        self.cache = {}

    def mass(self, mask):
        return sum((m & mask).bit_count() * w for m, w in self.classes)

    def choices(self, mask):
        # Words are in increasing price order. Identical binary partitions have
        # the same future value, so only their cheapest representative matters.
        total = self.mass(mask)
        seen = set()
        choices = []
        for word, supporters, cost in self.rows:
            yes = supporters & mask
            no = mask ^ yes
            key = min(yes, no)
            if not key or key in seen:
                continue
            seen.add(key)
            chance = self.mass(yes) / total
            entropy = bit_entropy(chance)
            choices.append((entropy / cost, word, cost, yes, no, chance))
        return choices

    def after(self, choice):
        _, _, cost, yes, no, p = choice
        return cost + p * self.followup(yes) + (1 - p) * self.followup(no)

    def followup(self, mask):
        if not mask & (mask - 1):
            return 0.
        if mask not in self.cache:
            choices = self.choices(mask)
            if not choices:
                value = 0.   # Remaining words cannot separate this leaf.
            elif mask.bit_count() <= 8:
                value = min(self.after(c) for c in choices)
            else:
                value = self.after(max(choices, key=lambda c: c[0]))
            self.cache[mask] = value
        return self.cache[mask]

    def select(self):
        choices = self.choices(self.full)
        if not choices:
            return None
        n = self.full.bit_count()
        if n > 160:
            # Full rollouts on the largest prior would exceed the decision
            # deadline. Use one-step information price until it is tractable.
            choice = max(choices, key=lambda c: c[0])
            return choice[1], "large_committee_split", None
        if n <= 8:
            shortlist = choices
        else:
            shortlist = sorted(choices, key=lambda c: -c[0])[:6]
        value, choice = min(((self.after(c), c) for c in shortlist), key=lambda x: x[0])
        return choice[1], "expected_followup_cost", value


def _behavior_distances(leader, others):
    """Exact disagreement probability for a random future button trajectory.

    After each prefix, stop with probability 1/8, otherwise press one uniform
    button. A product-machine linear system sums the entire infinite horizon.
    This developmental prior uses no board identity, test words or responses.
    """
    transitions, labels = bank()[:2]
    width = transitions.shape[1]
    pairs = width * width
    left = transitions[leader, :, None, :].astype(int)
    right = transitions[others, None, :, :].astype(int)
    successors = (left * width + right).reshape(len(others), pairs, len(ALPHABET))
    system = np.broadcast_to(np.eye(pairs), (len(others), pairs, pairs)).copy()
    boards = np.arange(len(others))[:, None]
    origins = np.arange(pairs)[None, :]
    for column in range(len(ALPHABET)):
        system[boards, origins, successors[:, :, column]] -= (7 / 8) / len(ALPHABET)
    disagree = (labels[leader, :, None] != labels[others, None, :]).reshape(len(others), pairs)
    return np.linalg.solve(system, (disagree / 8)[..., None])[..., 0, 0]


class Learner:
    def __init__(self, method="consistent"):
        if method not in ("consistent", "adaptive", "hybrid"):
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
        if self.method in ("adaptive", "hybrid") and len(self.alive):
            return self._choose_predictive(candidates)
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

    def _choose_predictive(self, candidates):
        # Sample a fixed spread of surviving rules. Neither future test words nor
        # the board state are visible here. Measure future disagreement on a
        # fixed, independently constructed set of probe sequences.
        self.last = dict(survivors=len(self.alive))
        if len(self.alive) == 1 or not candidates:
            self.last["mode"] = "identified_or_unaffordable"
            return None
        if self.method == "hybrid":
            weights = self._weights()
            if float(weights.max() / weights.sum()) >= .99:
                self.last["mode"] = "stage5_risk_threshold"
                return None
        indices = np.linspace(0, len(self.alive)-1, min(384,len(self.alive)), dtype=int)
        ids = self.alive[indices]
        weights = self._weights()[indices]
        weights = weights / weights.sum()
        transitions, labels, _, answers, lookup, _ = bank()
        probes = []
        for x in range(81):
            digits = []
            y = x
            for _ in range(4):
                y, b = divmod(y,3)
                digits.append(b)
            probes.append(tuple(digits) + (x % 3, (x // 3) % 3))
        predicted = np.array([indexed_bits(w,ids) for w in probes],dtype=float)
        total_one = predicted @ weights
        rows = answers[np.ix_([lookup[w] for w in candidates],ids)].astype(float)
        one_mass = rows @ weights
        one_probe = rows @ (weights[:,None] * predicted.T)
        cross = one_probe * (1-one_mass[:,None]-total_one[None,:]+one_probe)
        cross += (one_mass[:,None]-one_probe) * (total_one[None,:]-one_probe)
        values = cross.mean(axis=1) / np.array([len(w)+1 for w in candidates])
        best = int(np.argmax(values))
        if values[best] <= 1e-15:
            self.last["mode"] = "no_sampled_disagreement"
            return None
        # A stopping check requires agreement on every probe across the full
        # committee. No posterior confidence threshold is used.
        if len(self.alive) <= 512:
            all_predictions = np.array([indexed_bits(w,self.alive) for w in probes])
            if np.all(np.ptp(all_predictions,axis=1)==0):
                self.last["mode"] = "unanimous_probe_predictions"
                return None
        self.last.update(mode="expected_predictive_disagreement", score=float(values[best]), sampled=len(ids))
        return candidates[best]

    def _choose_adaptive(self, candidates):
        n = len(self.alive)
        self.last = dict(survivors=n)
        if n == 1:
            self.last["mode"] = "identified_in_index"
            return None
        if not candidates:
            self.last["mode"] = "no_affordable_disagreement"
            return None
        sizes, readings, lookup, priors = bank()[2:]
        # Robust stopping uses equal total prior mass per complexity stratum.
        # This provides a second, less simplicity-biased interpretation of the
        # same observations than the per-extra-state discount in candidate one.
        weights = priors[sizes[self.alive]]
        if n <= 64:
            leader_idx = int(np.argmax(weights))
            distances = _behavior_distances(self.alive[leader_idx], self.alive)
            risk = float(weights @ distances / weights.sum())
            self.last["forecast_disagreement"] = risk
            # Guard against a high average agreement hiding one consequential
            # alternative. A rival changing >=1/4 of future predictions is
            # worth a direct challenge even when its individual prior is tiny.
            self.last["max_forecast_disagreement"] = float(distances.max())
            if risk <= .001 and distances.max() <= .25:
                self.last["mode"] = "bounded_forecast_risk"
                return None
        if all(w in lookup for w in candidates):
            rows = readings[np.ix_([lookup[w] for w in candidates], self.alive)]
        else:
            rows = [self._bits(w) for w in candidates]
        plan = _CostTree(rows, candidates, weights).select()
        if plan is None:
            self.last["mode"] = "no_affordable_disagreement"
            return None
        word, mode, expected_cost = plan
        self.last.update(mode=mode, estimated_followup_including_query=expected_cost)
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
