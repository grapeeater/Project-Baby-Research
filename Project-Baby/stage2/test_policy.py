from copy import deepcopy
from dataclasses import fields
from itertools import product
from math import isclose
import unittest

from stage2.policy import GRID, HAZARDS, Policy
from stage2.public import Option, Task


def job(fee=.05):
    return Task((Option("u", .02), Option("v", .04)), fee, 1.)


class PolicyTests(unittest.TestCase):
    def test_finite_bayes_update_and_one_tick_for_both_samples(self):
        p = Policy("adaptive", 123)
        p.begin(job())
        self.assertEqual(.5, p.belief("u"))
        p.observe("u", True)
        m2 = sum(x*x for x in GRID)/len(GRID)
        self.assertAlmostEqual(2*m2, p.belief("u"))
        p.route(job())
        p.observe("u", True)
        after = sum(x**3 for x in GRID)/sum(x*x for x in GRID)
        self.assertEqual(1, p.tick)
        self.assertAlmostEqual(after, p.belief("u"))
        p.begin(job())
        self.assertAlmostEqual((1-.025)*after+.025*.5, p.belief("u"))
        self.assertEqual(2, p.badges["u"].count)

    def test_passive_value_against_independent_two_arm_enumeration(self):
        p = Policy("adaptive", 3)
        task = job()
        _, reason = p.begin(task)
        _, production = p.route(task)
        hazard = .025
        options = task.options
        # Enumerate q for both arms, first paid sample (if present), a
        # production outcome, and the expected next reward given that outcome.
        def best(weights, values):
            value = 0.
            first = True
            for chosen in range(2):
                current = sum(w*(q[chosen]-options[chosen].fee) for w,q in zip(weights, values))
                future = 0.
                for passed in (False, True):
                    returns = []
                    for following in range(2):
                        returns.append(sum(w*(q[chosen] if passed else 1-q[chosen])*
                            ((1-hazard)*q[following]+.5*hazard-options[following].fee)
                            for w,q in zip(weights,values)))
                    future += max(returns)
                if first or current+future > value:
                    value = current+future
                first = False
            return value
        values = list(product(GRID, repeat=2))
        weights = [1/len(values)]*len(values)
        base = best(weights,values)
        expected_u = sum(w*q[0] for w,q in zip(weights,values))-options[0].fee
        self.assertAlmostEqual(expected_u, production["options"][0]["expected_net"])
        for ix, row in enumerate(reason["candidates"]):
            val = 0.
            for passed in (False, True):
                branch = [w*(q[ix] if passed else 1-q[ix]) for w,q in zip(weights,values)]
                val += best(branch, values)
            self.assertAlmostEqual(val-base, row["expected_benefit"])

    def test_costs_and_redundant_sample(self):
        for method in ("baby", "adaptive", "adaptive_slow", "adaptive_fast"):
            self.assertIsNotNone(Policy(method, 7).begin(job(.001))[0])
            self.assertIsNone(Policy(method, 7).begin(job(100))[0])
            same = Task((Option("same", .03), Option("same", .01)), 0., 1.)
            policy = Policy(method, 2)
            probe, info = policy.begin(same)
            self.assertIsNone(probe)
            self.assertAlmostEqual(0., info["candidates"][0]["expected_benefit"])
            self.assertEqual(1, policy.route(same)[0])

    def test_volatility_learns_and_meta_ablation_preserves_conditional_evidence(self):
        p = Policy("baby", 56)
        task = Task((Option("alpha", 0.),), 10., 1.)
        for outcome in [False]*24 + [True]*18 + [False]*18 + [True]*18:
            p.begin(task)
            p.observe("alpha", outcome)
        self.assertGreater(p.belief("alpha"), .80)
        self.assertGreater(p.weights[-1], p.weights[0])
        frozen = deepcopy(p)
        frozen.reset_meta()
        self.assertEqual((1/3,)*3, frozen.weights)
        self.assertEqual(p.badges, frozen.badges)
        self.assertEqual(p.tick, frozen.tick)
        self.assertEqual(p.rng.getstate(), frozen.rng.getstate())
        self.assertEqual(.5, frozen.belief("new"))
        self.assertTrue(isclose(p.belief("new"), .5))
        noisy = Policy("baby", 56)
        for hit in [True,False]*32:
            noisy.begin(task)
            noisy.observe("alpha", hit)
        self.assertTrue(.25 < noisy.belief("alpha") < .75)
        self.assertEqual(3, len(p.meta()))
        self.assertEqual(HAZARDS, p.hazards)

    def test_queries_and_counterfactual_search_never_create_observations(self):
        p = Policy("baby", 5)
        p.begin(job())
        p.route(job())
        self.assertEqual({}, p.badges)
        weights = p.weights
        p.belief("never-exposed")
        self.assertEqual(weights, p.weights)
        self.assertEqual(["options","probe_fee","reward"], [field.name for field in fields(Task)])
        self.assertEqual(["badge","fee"], [field.name for field in fields(Option)])
        for offset in range(73):
            p.observe(f"badge{offset}", True)
        self.assertEqual(64, len(p.badges))

    def test_external_calendars_independent_of_outcomes(self):
        for method in ("periodic", "scheduled"):
            p, q = Policy(method, 555), Policy(method, 555)
            chosen = []
            for _ in range(65):
                b, _ = p.begin(job())
                c, _ = q.begin(job())
                self.assertEqual(b,c)
                if b is not None:
                    chosen.append(p.tick)
                    p.observe(b, True)
                    q.observe(c, False)
                # Shared exploitation can choose a different badge. Uniform
                # route tie-breaking must not change the external probe dates.
                if method == "scheduled" and p._classroom():
                    p.route(job())
                    q.route(job())
            if method == "periodic":
                self.assertEqual(list(range(8,65,8)), chosen)
            else:
                self.assertTrue(all((t-1)%32 < 12 for t in chosen))


if __name__ == "__main__":
    unittest.main()
