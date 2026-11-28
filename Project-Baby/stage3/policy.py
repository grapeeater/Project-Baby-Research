"""On-policy block-return learning. This module has no simulator or scoring imports."""
from math import isfinite, log, sqrt
from random import Random
import numpy as np
from stage2.policy import EPS, GRID, Policy as StageTwo


BLOCK = 8
EXPLORATION = .15
UCB_SCALE = .20
STRATEGIES = {
    "route_only": (1, False, ""),
    "single_1": (1, True, ""),
    "single_2": (2, True, ""),
    "single_5": (5, True, ""),
    "cross_surprise": (5, True, "surprise"),
    "cross_close": (5, True, "close"),
}
LEGACY = {"stage2_baby": "baby", "stage2_adaptive": "adaptive"}
FEATURES = ("constant", "relative_price", "uncertainty", "route_gap", "recent_error", "batch_cue")


class Ridge:
    """Unit-prior ridge with a rank-one inverse update and centered target."""
    def __init__(self, width):
        self.inverse = np.eye(width)
        self.coef = np.zeros(width)

    def __setstate__(self, state):
        # Protocol-5 loads can yield an ndarray view backed by private bytes.
        # Owning arrays keep native storage visible to the shared size audit.
        self.inverse = np.array(state["inverse"], copy=True)
        self.coef = np.array(state["coef"], copy=True)

    def score(self, x):
        prediction = float(.5 + x @ self.coef)
        bonus = UCB_SCALE * sqrt(max(0., float(x @ self.inverse @ x)))
        return dict(predicted_return=prediction, bonus=bonus, score=prediction+bonus)

    def update(self, x, reward):
        v = self.inverse @ x
        denom = 1. + float(x @ v)
        self.coef += v * ((reward - .5 - float(x @ self.coef)) / denom)
        self.inverse -= np.outer(v, v) / denom


class Prospect(StageTwo):
    """One real production observation can inform each later proxy job."""
    horizon = 2

    def _route_values(self, task, weights, local):
        if self.horizon == 2:
            return super()._route_values(task, weights, local)
        badges = tuple(local)
        mu = {b: tuple(sum(p*q for p,q in zip(GRID,row)) for row in local[b]) for b in badges}
        now = {b: sum(w*m for w,m in zip(weights,mu[b])) for b in badges}
        options = [dict(index=i, badge=o.badge, fee=o.fee, probability=now[o.badge],
                        expected_net=task.reward*now[o.badge]-o.fee, information_bonus=0.)
                   for i,o in enumerate(task.options)]
        fixed_values = 0.
        if self.horizon > 1:
            m2 = {b: tuple(sum(p*p*q for p,q in zip(GRID,row)) for row in local[b]) for b in badges}
            for delay in range(1, self.horizon):
                keep = tuple((1-h)**delay for h in self.hazards)
                future = {b: sum(w*(k*m+(1-k)*.5) for w,k,m in zip(weights,keep,mu[b]))
                          for b in badges}
                base = max(task.reward*future[o.badge]-o.fee for o in task.options)
                fixed_values += base
                for entry in options:
                    b = entry["badge"]
                    passed = failed = float("-inf")
                    for other in task.options:
                        c = other.badge
                        joint = sum(w*(k*(m2[b][i] if b==c else mu[b][i]*mu[c][i])
                                       +(1-k)*.5*mu[b][i]) for i,(w,k) in enumerate(zip(weights,keep)))
                        passed = max(passed, task.reward*joint - now[b]*other.fee)
                        failed = max(failed, task.reward*(future[c]-joint) - (1-now[b])*other.fee)
                    entry["information_bonus"] += max(0., passed+failed-base)
        for entry in options:
            entry["score"] = entry["expected_net"] + entry["information_bonus"]
        return max(entry["score"] for entry in options)+fixed_values, options

    def test_choice(self, task, eligible):
        local = {o.badge:self._rows(o.badge) for o in task.options}
        base, _ = self._route_values(task, self.weights, local)
        values = []
        for badge in eligible:
            expected = 0.
            for passed in (False,True):
                weights, rows, chance = self._condition(self.weights,local[badge],passed)
                branch, _ = self._route_values(task, weights, local | {badge:rows})
                expected += chance*branch
            benefit = max(0., expected-base)
            values.append(dict(badge=badge, probability=self.belief(badge),
                               expected_benefit=benefit, net_benefit=benefit-task.probe_fee))
        chosen = self._choose(values, "net_benefit")
        paid = chosen["badge"] if chosen["net_benefit"] > EPS else None
        return paid, dict(candidates=values, expected_benefit=chosen["expected_benefit"],
                          net_benefit=chosen["net_benefit"], selected=paid,
                          criterion="positive expected benefit after fee")


class Controller:
    def __init__(self, method, seed):
        if method not in {*LEGACY, "baby", "linucb", "no_context", "one_step", "untrained", "transfer_reset"}:
            raise ValueError(f"Unknown strategy controller {method}")
        self.method = method
        self.base = StageTwo(LEGACY[method], seed) if method in LEGACY else Prospect("baby", seed)
        self.meta_rng = Random(f"investigation-block/{seed}")
        self.eligible = ("route_only","single_1") if method == "one_step" else tuple(STRATEGIES)
        self.jobs = 0
        self.pending = False
        self.recent_error = .5
        self.reset_strategy()

    def __setstate__(self, state):
        self.__dict__.update(state)
        if self.block_feature is not None:
            self.block_feature = np.array(self.block_feature, copy=True)

    def reset_strategy(self):
        if self.pending or self.jobs % BLOCK:
            raise ValueError("Reset a strategy learner only at a completed block boundary")
        self.counts = dict.fromkeys(self.eligible, 0)
        self.totals = dict.fromkeys(self.eligible, 0.)
        self.block_sum = 0.
        self.strategy = None
        self.last_score = None
        self.block_feature = None
        self.probability = 1.
        self.context = {}
        width = 1 if self.method == "no_context" else len(FEATURES)
        if self.method == "linucb":
            self.models = {s:Ridge(width) for s in self.eligible}
        elif self.method not in LEGACY and self.method != "untrained":
            self.models = {"shared":Ridge(width*(5+len(self.eligible)))}
        else:
            self.models = {}

    def belief(self, badge):
        return self.base.belief(badge)

    def _context(self, task):
        local = {o.badge:self.base._rows(o.badge) for o in task.options}
        uncertainties = []
        for b,rows in local.items():
            second = sum(w*sum(p*p*q for p,q in zip(GRID,row)) for w,row in zip(self.base.weights,rows))
            uncertainties.append(sqrt(max(0.,second-self.belief(b)**2))/.45)
        routes = sorted((self.belief(o.badge)-o.fee/task.reward for o in task.options), reverse=True)
        gap = min(1., routes[0]-routes[1]) if len(routes)>1 else 1.
        return dict(zip(FEATURES, (1., min(1.,5*task.probe_fee/task.reward),
                    sum(uncertainties)/len(uncertainties), gap, self.recent_error,
                    1. if task.cue == "batch" else -1.)))

    def _feature(self, strategy, context):
        if self.method == "no_context":
            x = np.ones(1)
        else:
            x = np.asarray([context[f] for f in FEATURES])
        if self.method == "linucb":
            return x
        horizon, can_test, second = STRATEGIES[strategy]
        parts = [1., float(can_test), log(horizon)/log(5), float(second=="surprise"), float(second=="close")]
        parts.extend(.7*int(strategy==arm) for arm in self.eligible)
        z = np.asarray(parts)
        z /= np.linalg.norm(z)
        # Owned allocation. Snapshots retain only the selected block feature.
        return np.outer(z,x).reshape(-1).copy()

    def _model(self, strategy):
        return self.models[strategy if self.method == "linucb" else "shared"]

    def _select(self, task):
        self.context = self._context(task)
        if self.method == "untrained":
            self.strategy = self.meta_rng.choice(self.eligible)
            self.probability = 1/len(self.eligible)
            return {}
        features = {s:self._feature(s,self.context) for s in self.eligible}
        scores = {s:self._model(s).score(x) for s,x in features.items()}
        maximum = max(r["score"] for r in scores.values())
        best = [s for s,v in scores.items() if v["score"] >= maximum-EPS]
        explore = self.meta_rng.random() < EXPLORATION
        self.strategy = self.meta_rng.choice(self.eligible if explore else best)
        self.probability = EXPLORATION/len(self.eligible)
        if self.strategy in best:
            self.probability += (1-EXPLORATION)/len(best)
        self.block_feature = features[self.strategy]
        self.last_score = scores[self.strategy]["predicted_return"]
        return scores

    def _metadata(self):
        horizon = 2 if self.method in LEGACY else STRATEGIES[self.strategy][0]
        return dict(strategy=self.strategy, horizon=horizon, block=self.jobs//BLOCK,
                    block_start=self.jobs%BLOCK==0, evidence=self.counts.copy(),
                    context=self.context, selection_probability=self.probability)

    def begin(self, task):
        if self.pending:
            raise ValueError("Previous job is still open")
        if not task.options or task.reward <= 0 or task.probe_fee < 0:
            raise ValueError("Invalid public task")
        self.pending = True
        estimates = {}
        if self.method in LEGACY:
            self.strategy = "stage2_two_job"
            selected, reason = self.base.begin(task)
        else:
            self.base.tick += 1
            if self.jobs % BLOCK == 0:
                estimates = self._select(task)
            self.base.horizon, can_test, _ = STRATEGIES[self.strategy]
            badges = tuple(dict.fromkeys(o.badge for o in task.options))
            if can_test:
                selected, reason = self.base.test_choice(task,badges)
            else:
                selected, reason = None, self._skipped("route without paid information")
            reason.update(self.base._public_state(badges))
        self.first = selected
        self.second_considered = False
        self.first_probability = self.belief(selected) if selected is not None else None
        # Preserve Stage II's per-badge evidence as a separate field.
        reason["badge_evidence"] = reason["evidence"]
        reason.update(self._metadata(), estimates=estimates, probe_fee=task.probe_fee)
        return selected, reason

    @staticmethod
    def _skipped(why):
        return dict(selected=None, criterion=why, candidates=[], expected_benefit=None, net_benefit=None)

    def second(self, task, first_badge, passed):
        if (not self.pending or self.second_considered or self.first is None or
                first_badge != self.first or not isinstance(passed,bool)):
            raise ValueError("Second diagnostic requires the first purchased observation")
        self.second_considered = True
        why = "strategy permits at most one paid observation"
        if self.method not in LEGACY:
            guard = STRATEGIES[self.strategy][2]
            if guard:
                p = self.first_probability if passed else 1-self.first_probability
                net = sorted((self.belief(o.badge)-o.fee/task.reward for o in task.options), reverse=True)
                close = len(net)>1 and net[0]-net[1] < .24
                opened = (guard=="surprise" and p < .40) or (guard=="close" and close)
                eligible = tuple(dict.fromkeys(o.badge for o in task.options if o.badge != first_badge))
                if opened and eligible:
                    selected, reason = self.base.test_choice(task,eligible)
                    reason.update(self._metadata(), guard=guard, first_outcome_probability=p,
                                  current_route_gap=net[0]-net[1])
                    return selected, reason
                why = "first outcome did not pass the second-test guard"
        return None, self._skipped(why) | self._metadata()

    def observe(self, badge, passed):
        before = self.base.belief(badge)
        events = self.base.observe(badge, passed)
        self.recent_error = .90*self.recent_error + .10*abs(int(passed)-before)
        return events

    def route(self, task):
        index, reason = self.base.route(task)
        reason["badge_evidence"] = reason["evidence"]
        reason.update(self._metadata())
        return index, reason

    def finish(self, realized_net_fraction):
        if not self.pending or not isfinite(realized_net_fraction):
            raise ValueError("Finish requires an open job and a finite observed net return")
        self.pending = False
        self.jobs += 1
        self.block_sum += realized_net_fraction
        n = (self.jobs-1) % BLOCK + 1
        out = dict(updated=False, strategy=self.strategy, jobs=n, block_return=None,
                   blocks_for_strategy=self.counts.get(self.strategy,0),
                   prediction_before=None, prediction_after=None)
        if n == BLOCK:
            reward = self.block_sum/BLOCK
            self.block_sum = 0.
            self.counts[self.strategy] = self.counts.get(self.strategy,0)+1
            self.totals[self.strategy] = self.totals.get(self.strategy,0.)+reward
            out.update(block_return=reward, blocks_for_strategy=self.counts[self.strategy])
            if self.models:
                model = self._model(self.strategy)
                model.update(self.block_feature, reward)
                out.update(updated=True, prediction_before=self.last_score,
                           prediction_after=model.score(self.block_feature)["predicted_return"])
        return out
