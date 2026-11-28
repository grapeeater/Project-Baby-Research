from collections import deque
from dataclasses import fields
import unittest

from .public import Task, goal_reached
from .world import Episode, PHASES, World, oracle_distance, oracle_plan


def literal_distance(ep):
    """A separate search actually tries all four choices on every station."""
    queue=deque([(ep.state,0)])
    seen={ep.state}
    while queue:
        state,distance=queue.popleft()
        if goal_reached(ep.task,state):
            return distance
        for s in range(len(state)):
            for press in range(4):
                trial=Episode(ep.task,state,ep.buttons)
                result=trial.step((s,press))
                if result not in seen:
                    seen.add(result)
                    queue.append((result,distance+1))
    raise AssertionError("unreachable reference")


class WorldTests(unittest.TestCase):
    def setUp(self):
        self.w=World(-401)  # local fixture worlds are separate from the official allocation

    def test_exhaustive_actions_oracle_and_physical_execution(self):
        for p in PHASES:
            for i in range(4):
                ep=self.w.episode(p,i)
                self.assertEqual(oracle_distance(ep),literal_distance(ep))
                sequence=oracle_plan(ep)
                self.assertEqual(len(sequence),oracle_distance(ep))
                for station,press in sequence:
                    before=oracle_distance(ep)
                    ep.step((station,press))
                    self.assertEqual(oracle_distance(ep),before-1)
                self.assertTrue(goal_reached(ep.task,ep.state))

    def test_protected_gate_blocks_even_a_correct_press_but_partial_state_survives(self):
        ep=Episode(Task(((1,2),(2,1)), ((0,1),), (1,)), (0,2), ((1,3,2),(2,2,0)))
        self.assertEqual(ep.step((1,0)), (0,2))
        self.assertEqual(ep.step((0,0)), (0,2))
        self.assertEqual(ep.step((0,1)), (1,2))
        self.assertEqual(ep.step((0,3)), (2,2))
        self.assertEqual(ep.step((0,2)), (3,2))
        self.assertEqual(ep.step((1,0)), (3,3))
        self.assertEqual(ep.step((0,2)), (3,3))
        for action in ((-1,0),(1,4),(True,1),(1,),None):
            with self.assertRaises(ValueError):
                ep.step(action)

    def test_source_coverage_and_unseen_mechanism_compositions(self):
        source_pairs=set()
        source_widths=set()
        all_visible=set()
        examples=0
        for i in range(20):
            t=self.w.episode("source",i).task
            examples+=bool(t.links)
            source_pairs.add(t.attrs[t.goals[0]])
            source_widths.add(len(t.links))
            all_visible.update(t.attrs)
        self.assertEqual(examples,5)
        self.assertEqual(source_widths,{0,1})
        self.assertEqual(source_pairs,all_visible)
        self.assertEqual(len(source_pairs),20)
        unseen=set()
        for i in range(4):
            t=self.w.episode("transfer",i).task
            pair=t.attrs[t.goals[0]]
            unseen.add(pair)
            self.assertNotIn(pair,all_visible)
            for axis in range(2):
                self.assertIn(pair[axis],{other[axis] for other in self.w.ordinary_pairs})
            c=self.w.episode("composition",i)
            self.assertTrue(set(c.task.attrs)<=source_pairs)
            self.assertGreater(len(c.task.links),max(source_widths))
            self.assertEqual(oracle_distance(c),12 if i==3 else 9)
        self.assertEqual(len(unseen),4)

    def test_world_identity_and_public_information(self):
        self.assertEqual([f.name for f in fields(Task)],["attrs","links","goals"])
        self.assertEqual(set(self.w.source_pairs),set(self.w.ordinary_pairs+self.w.joint_pairs))
        commands1=dict((p,self.w.commands(p)) for p in self.w.source_pairs)
        other=World(-10101)
        self.assertTrue(any(other.commands(p)!=v for p,v in commands1.items() if p in other.source_pairs))
        for p in PHASES:
            for i in range(8):
                a,b=self.w.episode(p,i),World(-401).episode(p,i)
                self.assertEqual(a,b)
                self.assertEqual(a.state,(0,)*len(a.task.attrs))
                self.assertEqual(len(set(a.task.attrs)),len(a.task.attrs))
        # Different causal rules can explain identical public fields before a
        # purchase. A learner requires the actual feedback to tell these apart.
        ep=self.w.episode("change",0)
        old=Episode(ep.task,ep.state,tuple(self.w.commands(pair) for pair in ep.task.attrs))
        self.assertEqual(ep.task,old.task)
        self.assertNotEqual(ep.buttons,old.buttons)

    def test_paired_changes_and_unaffected_retention(self):
        changed_indices=set()
        for pair in self.w.ordinary_pairs:
            changed=[i for i,(a,b) in enumerate(zip(self.w.commands(pair),self.w.commands(pair,True))) if a!=b]
            self.assertEqual(len(changed),int(pair in self.w.changed_pairs))
            changed_indices.update(changed)
        self.assertEqual(len(changed_indices),1)
        for i in range(25):
            retained=self.w.episode("retention",i)
            self.assertTrue(set(retained.task.attrs)<=set(self.w.unaffected_pairs))
            self.assertEqual(retained.buttons,tuple(self.w.commands(p) for p in retained.task.attrs))
        for i in range(8):
            ep=self.w.episode("conventional",i)
            self.assertIn(ep.task.attrs[ep.task.goals[0]],self.w.joint_pairs)

    def test_permuted_addresses_preserve_realized_consequences(self):
        ep=self.w.episode("composition",3)
        n=len(ep.state)
        address={i:n-1-i for i in range(n)}
        t=Task(tuple(reversed(ep.task.attrs)), tuple((address[a],address[b]) for a,b in ep.task.links),
               tuple(address[k] for k in ep.task.goals))
        alt=Episode(t,tuple(reversed(ep.state)),tuple(reversed(ep.buttons)))
        for s,b in oracle_plan(ep):
            self.assertEqual(alt.step((address[s],b)),tuple(reversed(ep.step((s,b)))))
        self.assertTrue(goal_reached(alt.task,alt.state))
