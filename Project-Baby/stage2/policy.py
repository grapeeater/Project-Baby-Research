"""Finite Bayesian experiment selection from public tasks and chosen outcomes."""
from collections import OrderedDict
from dataclasses import dataclass
from random import Random


GRID = (.05, .25, .5, .75, .95)
PRIOR = (1 / len(GRID),) * len(GRID)
HAZARDS = (.001, .025, .12)
FIXED = {"adaptive_slow": .001, "adaptive": .025, "adaptive_fast": .12}
SCHEDULES = {"scheduled", "periodic"}
MAX_BADGES = 64
EPS = 1e-12


def normalise(row):
    total = sum(row)
    return tuple(value / total for value in row)


@dataclass
class Evidence:
    tick: int
    rows: tuple
    count: int


class Policy:
    """One begin() per task, one observe() per actual read or production result."""

    def __init__(self, method, seed):
        if method not in {"baby", "baby_reset", *FIXED, *SCHEDULES}:
            raise ValueError(f"Unknown policy {method}")
        self.method = method
        self.hazards = (FIXED[method],) if method in FIXED else HAZARDS
        self.rng = Random(seed)
        self.calendar = Random(f"fixed-investigation-calendar/{seed}")
        self.tick = 0
        self.badges = OrderedDict()
        self.reset_meta()

    def reset_meta(self):
        self.weights = (1 / len(self.hazards),) * len(self.hazards)

    def meta(self):
        return dict(zip(map(str, self.hazards), self.weights))

    def _rows(self, badge):
        known = self.badges.get(badge)
        if known is None:
            return (PRIOR,) * len(self.hazards)
        elapsed = self.tick - known.tick
        if not elapsed:
            return known.rows
        rows = []
        for h, row in zip(self.hazards, known.rows):
            keep = (1-h) ** elapsed
            rows.append(tuple(keep*q + (1-keep)*base for q, base in zip(row, PRIOR)))
        return tuple(rows)

    @staticmethod
    def _mean(weights, rows):
        return sum(w * sum(p*q for p, q in zip(GRID, row)) for w, row in zip(weights, rows))

    def belief(self, badge):
        return self._mean(self.weights, self._rows(badge))

    @staticmethod
    def _condition(weights, rows, passed):
        updated = []
        likelihoods = []
        for row in rows:
            products = tuple(q * (p if passed else 1-p) for q, p in zip(row, GRID))
            likelihoods.append(sum(products))
            updated.append(normalise(products))
        weighted = tuple(w*l for w, l in zip(weights, likelihoods))
        return normalise(weighted), tuple(updated), sum(weighted)

    def observe(self, badge, passed):
        if not isinstance(passed, bool):
            raise ValueError("observe requires a recorded binary outcome")
        rows = self._rows(badge)
        before = self._mean(self.weights, rows)
        self.weights, rows, _ = self._condition(self.weights, rows, passed)
        count = self.badges[badge].count + 1 if badge in self.badges else 1
        self.badges[badge] = Evidence(self.tick, rows, count)
        self.badges.move_to_end(badge)
        evicted = None
        if len(self.badges) > MAX_BADGES:
            evicted, _ = self.badges.popitem(last=False)
        after = self._mean(self.weights, rows)
        event = "pass" if passed else "failure"
        events = [f"{badge}: observed {event}; estimated reliability {before:.3f} to {after:.3f} (n={count})"]
        if evicted is not None:
            events.append(f"Released least recently observed badge {evicted}")
        return events

    def _route_values(self, task, weights, local):
        # First and second within-hazard moments suffice for the joint law of
        # one chosen outcome now and one possible outcome on the following job.
        means = {}
        seconds = {}
        now = {}
        future = {}
        for badge, rows in local.items():
            means[badge] = tuple(sum(p*q for p,q in zip(GRID,row)) for row in rows)
            seconds[badge] = tuple(sum(p*p*q for p,q in zip(GRID,row)) for row in rows)
            now[badge] = sum(w*m for w,m in zip(weights, means[badge]))
            future[badge] = sum(w*((1-h)*m + .5*h)
                                for w,h,m in zip(weights, self.hazards, means[badge]))
        future_base = max(task.reward*future[o.badge] - o.fee for o in task.options)
        options = []
        for index, option in enumerate(task.options):
            b, fee = option.badge, option.fee
            p_now = now[b]
            best_pass = best_fail = float("-inf")
            for candidate in task.options:
                other = candidate.badge
                joint = 0.
                for k, (w, h) in enumerate(zip(weights, self.hazards)):
                    cross = seconds[b][k] if b == other else means[b][k]*means[other][k]
                    joint += w * ((1-h)*cross + h*.5*means[b][k])
                # Unnormalised expected next reward, grouped by current report.
                best_pass = max(best_pass, task.reward*joint - p_now*candidate.fee)
                best_fail = max(best_fail, task.reward*(future[other]-joint) - (1-p_now)*candidate.fee)
            immediate = task.reward * p_now - fee
            gain = max(0., best_pass + best_fail - future_base)
            options.append(dict(index=index, badge=b, fee=fee, probability=p_now, expected_net=immediate,
                                information_bonus=gain, score=immediate+gain))
        value = max(o["score"] for o in options) + future_base
        return value, options

    def _public_state(self, badges):
        intervals = {}
        for badge in badges:
            rows = self._rows(badge)
            mass = [sum(w*row[i] for w,row in zip(self.weights,rows)) for i in range(len(GRID))]
            lower = next(i for i in range(len(GRID)) if sum(mass[:i+1]) >= .05)
            upper = next(i for i in range(len(GRID)) if sum(mass[:i+1]) >= .95)
            intervals[badge] = [GRID[lower], GRID[upper]]
        return dict(policy=self.method, beliefs={b: self.belief(b) for b in badges},
                    interval90=intervals,
                    evidence={b: self.badges[b].count if b in self.badges else 0 for b in badges},
                    hazards=self.meta())

    def _choose(self, scored, key):
        best = max(row[key] for row in scored)
        tied = [row for row in scored if row[key] >= best-EPS]
        return tied[0] if len(tied) == 1 else self.rng.choice(tied)

    def _classroom(self):
        return (self.tick - 1) % 32 < 12

    def begin(self, task):
        if not task.options:
            raise ValueError("empty public route set")
        self.tick += 1
        badges = tuple(dict.fromkeys(o.badge for o in task.options))
        reason = self._public_state(badges)
        reason.update(probe_fee=task.probe_fee, candidates=[], expected_benefit=None, net_benefit=None)
        if self.method in SCHEDULES:
            if self.method == "scheduled":
                due = self._classroom() and self.calendar.random() < .48
                reason["criterion"] = "scheduled classroom" if self._classroom() else "scheduled exploitation"
            else:
                due = self.tick % 8 == 0
                reason["criterion"] = "one paid sample per eight jobs"
            probe = self.calendar.choice(badges) if due else None
        else:
            local = {b: self._rows(b) for b in badges}
            baseline, _ = self._route_values(task, self.weights, local)
            for b in badges:
                value = 0.
                for passed in (False, True):
                    weights, rows, chance = self._condition(self.weights, local[b], passed)
                    conditional = dict(local)
                    conditional[b] = rows
                    branch, _ = self._route_values(task, weights, conditional)
                    value += chance*branch
                benefit = max(0., value - baseline)
                reason["candidates"].append(dict(badge=b, probability=reason["beliefs"][b],
                    expected_benefit=benefit, net_benefit=benefit-task.probe_fee))
            candidate = self._choose(reason["candidates"], "net_benefit")
            probe = candidate["badge"] if candidate["net_benefit"] > EPS else None
            reason.update(expected_benefit=candidate["expected_benefit"], net_benefit=candidate["net_benefit"],
                          criterion="buy when expected two-job benefit exceeds sample fee")
        reason["selected"] = probe
        return probe, reason

    def route(self, task):
        badges = tuple(dict.fromkeys(o.badge for o in task.options))
        local = {b: self._rows(b) for b in badges}
        _, options = self._route_values(task, self.weights, local)
        if self.method == "scheduled" and self._classroom():
            selected = self.rng.choice(options)
            criterion = "uniform classroom trial"
        else:
            selected = self._choose(options, "score")
            criterion = "current net reward plus passive sample value"
        reason = self._public_state(badges)
        reason.update(selected=selected["index"], options=options, criterion=criterion)
        return selected["index"], reason
