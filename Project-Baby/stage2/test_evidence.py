"""Independent finite reference after history and tests of the scored recovery metric."""
import unittest
from itertools import product
from copy import deepcopy

from .analysis import recover
from .policy import Policy, GRID
from .public import Task, Option


class IndependentChecks(unittest.TestCase):
    def test_paid_test_values_after_mixed_history(self):
        task=Task((Option('a',.05),Option('b',.10)),.03,2.)
        agent=Policy('baby',337)
        for badge,outcome in [('a',True),('b',False),('a',True),('a',False),('b',True)]:
            agent.begin(task)
            agent.observe(badge,outcome)
        selected,reason=agent.begin(task)
        # Enumerate the complete joint distribution at this observed instant.
        atoms=[]
        for h,w in zip(agent.hazards,agent.weights):
            ix=agent.hazards.index(h)
            for a,b in product(range(len(GRID)),repeat=2):
                prob=w*agent._rows('a')[ix][a]*agent._rows('b')[ix][b]
                atoms.append((prob,(GRID[a],GRID[b]),h))
        def unnormalized_value(worlds):
            choices=[]
            for j,o in enumerate(task.options):
                now=sum(w*(ps[j]*task.reward-o.fee) for w,ps,h in worlds)
                for y in (False,True):
                    branches=[(w*(ps[j] if y else 1-ps[j]),ps,h) for w,ps,h in worlds]
                    now+=max(sum(w*((ps[k]*(1-h)+.5*h)*task.reward-f.fee)
                                 for w,ps,h in branches) for k,f in enumerate(task.options))
                choices.append(now)
            return max(choices)
        base=unnormalized_value(atoms)
        for j,candidate in enumerate(reason['candidates']):
            val=sum(unnormalized_value([(w*(ps[j] if y else 1-ps[j]),ps,h) for w,ps,h in atoms])
                    for y in (False,True))-base
            self.assertAlmostEqual(val,candidate['expected_benefit'])
        self.assertEqual(selected is not None,reason['net_benefit']>1e-12)

    def test_unobserved_futures_cannot_change_a_decision(self):
        from .world import World
        world=World(-650)
        a,b=Policy('baby',9),Policy('baby',9)
        for i in range(100):
            stable=world.round('parcel','stable',i)
            sudden=world.round('parcel','sudden',i)
            self.assertEqual(stable.task,sudden.task)
            self.assertEqual(a.begin(stable.task),b.begin(sudden.task))
            # Clamp the received feedback to exactly the same public sequence.
            option=stable.task.options[i%2].badge
            a.observe(option,i%3!=0)
            b.observe(option,i%3!=0)
            self.assertEqual(a.route(stable.task),b.route(sudden.task))

    def test_recovery_counts_only_changed_materially_optimal_choices(self):
        rows=[]
        for i in range(9):
            q={'a':.2 if i<2 else .95,'b':.5}
            rows.append(dict(i=i,domain='unit',method='baby',scenario='sudden',seed=-30,
               q=q.copy(),target='a',pred=q.copy(),options=[dict(badge='a',fee=0.),dict(badge='b',fee=0.)],
               reward=2.,badge='a' if i>=3 else 'b',changes=[2]))
        event=recover(rows)[0]
        self.assertEqual((event['eligible'],event['recovered'],event['restricted_delay']),(7,5,5))
        for r in rows:
            r['badge']='b'
        event=recover(rows)[0]
        self.assertEqual((event['recovered'],event['restricted_delay']),(None,7))
