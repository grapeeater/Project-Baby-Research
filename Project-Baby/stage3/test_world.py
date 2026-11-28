from dataclasses import fields
from fractions import Fraction
import unittest

from stage2.policy import Policy as FrozenPolicy
from stage2.public import Option
from .world import CONDITIONS, Task, World


class MirroredPrivateModes(World):
    """Counterfactual fixture. Opposite private modes, identical public work orders."""
    def _bits(self, *keys):
        value = super()._bits(*keys)
        return value ^ 1 if keys[0] == "private-hidden-mode" else value


def exact_policy(laws, fees, probe_price):
    """Independently value every legal one-job conditional diagnostic tree.

    Work with unnormalized rational branch masses so the same action is
    chosen for all latent worlds still consistent with a received history.
    """
    def backup(weights, untested):
        mass = sum(weights)
        candidates = {
            ("commit", j): sum(w * (q[j]-fees[j]) for w,q in zip(weights,laws))
            for j in range(2)
        }
        continuations = {}
        for j in untested:
            branches = []
            value = -mass * probe_price
            for passed in (False, True):
                after = tuple(w * (q[j] if passed else 1-q[j]) for w,q in zip(weights,laws))
                policy, subvalue = backup(after, untested-{j})
                branches.append(policy)
                value += subvalue
            candidates["test", j] = value
            continuations[j] = branches
        best = max(candidates, key=candidates.get)
        policy = (*best, *continuations[best[1]]) if best[0]=="test" else best
        return policy, candidates[best]
    return backup((Fraction(1,2), Fraction(1,2)), {0,1})


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.seed = -87012  # independent development fixture
        self.world = World(self.seed)

    def test_conditional_second_test_on_actual_joint_sensor_fixture(self):
        ep = self.world.round("parcel", "coupled", 0)
        mirrored = MirroredPrivateModes(self.seed).round("parcel", "coupled", 0)
        labels = [o.badge for o in sorted(ep.task.options, key=lambda o:-o.fee)]
        rational = lambda x: Fraction(str(x))
        fees = [rational(next(o.fee for o in ep.task.options if o.badge==b)) /
                rational(ep.task.reward) for b in labels]
        price = rational(ep.task.probe_fee)/rational(ep.task.reward)
        self.assertEqual((fees, price), ([Fraction(1,4),Fraction(1,50)],Fraction(3,200)))
        laws = [tuple(rational(e.probabilities[b]) for b in labels) for e in (ep,mirrored)]
        self.assertEqual(set(laws), {(Fraction(94,100),Fraction(38,100)),
                                     (Fraction(22,100),Fraction(90,100))})
        policy, value = exact_policy(laws,fees,price)
        # B failure opens a valuable second test of A. B pass warrants an
        # immediate commitment to B. This is the optimum over both orderings.
        self.assertEqual(policy, ("test", 1, ("test", 0, ("commit",1), ("commit",0)), ("commit",1)))
        self.assertEqual(value, Fraction(685752,1000000))

    def test_information_needed_later_can_be_bought_on_a_dominated_menu(self):
        ep = self.world.round("parcel", "delayed", 0)
        following = [self.world.round("parcel", "delayed", i) for i in (1,2)]
        target = ep.target_badge
        for issue in [ep, *following[:1]]:
            prices = {o.badge:o.fee/issue.task.reward for o in issue.task.options}
            self.assertAlmostEqual(prices[target], .99)
            self.assertLess(1.-prices[target], .72-.015)
        later = following[1]
        self.assertAlmostEqual(later.task.options[0].fee, later.task.options[1].fee)
        self.assertAlmostEqual(later.task.probe_fee/later.task.reward, .18)
        # Compute the value on just the third job for an uninformative prior.
        # Production evidence from the first two fixed alternatives has the
        # same likelihood in either mode. No future outcome is observed here.
        q_hi, q_lo = .94, .18
        p = (q_hi+q_lo)/2
        after_pass = (q_hi*q_hi+q_lo*q_lo)/(2*p)
        after_failure = (q_hi*(1-q_hi)+q_lo*(1-q_lo))/(2*(1-p))
        improvement = p*max(after_pass,.72)+(1-p)*max(after_failure,.72)-max(p,.72)
        self.assertAlmostEqual(improvement,.0548)
        self.assertGreater(improvement, ep.task.probe_fee/ep.task.reward)
        self.assertEqual(ep.probabilities, later.probabilities)

    def test_same_menu_and_received_history_cannot_reveal_private_mode(self):
        mirror = MirroredPrivateModes(self.seed)
        self.assertEqual([f.name for f in fields(Task)], ["options","probe_fee","reward","cue"])
        self.assertEqual([f.name for f in fields(Option)], ["badge","fee"])
        policies = [FrozenPolicy("adaptive",12) for _ in range(2)]
        for i in range(128):
            real = self.world.round("parcel","coupled",i)
            altered = mirror.round("parcel","coupled",i)
            self.assertEqual(real.task, altered.task)
            self.assertNotEqual(real.probabilities, altered.probabilities)
            self.assertEqual(policies[0].begin(real.task), policies[1].begin(altered.task))
            # Supply identical legal feedback to both historical controllers.
            label = real.task.options[0].badge
            for controller in policies:
                controller.observe(label, i%3 == 0)
            self.assertEqual(policies[0].route(real.task), policies[1].route(altered.task))

    def test_paid_diagnostics_are_order_independent_and_do_not_change_production(self):
        for domain in ("parcel","stream"):
            retained = set()
            for i in range(12):
                a,b,c = [self.world.round(domain,"coupled",i) for _ in range(3)]
                labels = [opt.badge for opt in a.task.options]
                left = {badge:a.probe(badge) for badge in labels}
                right = {badge:b.probe(badge) for badge in reversed(labels)}
                self.assertEqual(left,right)
                for episode in (a,b):
                    with self.assertRaises(ValueError):
                        episode.probe(labels[0])
                x, observed = a.execute(0)
                y, permuted = b.execute(0)
                z, untested = c.execute(0)
                self.assertEqual((x,observed), (y,permuted))
                self.assertEqual(x,z)
                self.assertEqual(observed["actions"], untested["actions"])
                self.assertEqual(observed["total_ticks"],6)
                self.assertEqual(untested["total_ticks"],4)
                self.assertEqual(observed["diagnostic_ticks"],2)
                self.assertEqual(observed["route_fee"],a.task.options[0].fee)
                self.assertEqual(x, observed["reading"] == str(a._payload))
                retained.add(observed["retained_bytes"])
                with self.assertRaises(ValueError):
                    a.execute(1)
                with self.assertRaises(ValueError):
                    c.probe(labels[0])
            self.assertEqual(retained, {0} if domain=="parcel" else {0,3})

    def test_registered_horizons_labels_change_marks_and_fallible_cues(self):
        source = self.world.round("parcel","source",0)
        retention = self.world.round("parcel","retention",0)
        self.assertEqual(set(source.probabilities),set(retention.probabilities))
        self.assertFalse(set(source.probabilities) & set(self.world.round("stream","delayed",0).probabilities))
        for condition in (*CONDITIONS,"source","retention"):
            horizon = {"source":512, "retention":64}.get(condition,128)
            rows = [self.world.round("parcel",condition,i) for i in range(horizon)]
            actual = tuple(i for i in range(1,horizon) if rows[i-1].probabilities != rows[i].probabilities)
            self.assertEqual(rows[0].change_points,actual)
            self.assertEqual({r.task.cue for r in rows}, {"batch","single"})
            self.assertTrue(all(r.task.reward>0 and r.task.probe_fee>0 for r in rows))
            with self.assertRaises(ValueError):
                self.world.round("parcel",condition,horizon)
        self.assertEqual(self.world.round("parcel","stable",0).change_points,())
        hints = {World(seed).round("stream","delayed",i).task.cue
                 for seed in (-1,-2,-3) for i in range(8)}
        self.assertEqual(hints, {"batch","single"})  # all three initial work orders actually persist
        with self.assertRaises(ValueError):
            self.world.round("stream","retention",0)


if __name__ == "__main__":
    unittest.main()
