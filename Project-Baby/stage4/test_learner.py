import ast
from copy import deepcopy
from itertools import product
from pathlib import Path
import pickle
import unittest

from .learner import Controller, METHODS, fit_roles
from .public import Task


def task(attrs=((0,0),), links=(), goals=(0,)):
    return Task(attrs, links, goals)


def feed_script(controller, attrs, buttons):
    t = task((attrs,))
    controller.start(t)
    for d,b in enumerate(buttons):
        controller.observe(t,(d,), (0,b), (d+1,),True)


class LearnerTests(unittest.TestCase):
    def test_role_weights_by_explicit_command_hypothesis_enumeration(self):
        rows = [((0,0),1), ((0,1),1), ((1,0),6)]
        actual, _ = fit_roles(rows)
        evidences = []
        for axis in range(4):
            def project(k):
                return ((), (k[0],), (k[1],), k)[axis]
            groups = sorted(set(project(k) for k,m in rows))
            evidence = 0.
            for assignment in product(range(4), repeat=len(groups)):
                p = .25**len(groups)
                for k,mask in rows:
                    cmd = assignment[groups.index(project(k))]
                    correct = bool(mask & (1<<cmd))
                    exceptional = sum(bool(mask & (1<<b)) for b in range(4)) / 4
                    p *= .92*correct + .08*exceptional
                evidence += p
            evidences.append(evidence)
        for p, z in zip(actual, evidences):
            self.assertAlmostEqual(p,z/sum(evidences))

    def test_archive_requires_three_actual_advances_on_one_station(self):
        a = Controller("baby")
        t = task(((1,2),(0,4)))
        a.start(t)
        a.observe(t,(0,0),(0,3),(1,0),True)
        a.observe(t,(1,0),(0,1),(1,0),True)
        a.observe(t,(1,0),(0,0),(2,0),True)
        self.assertFalse(a.scripts)
        a.observe(t,(2,0),(0,2),(3,0),True)
        self.assertEqual(a.scripts,{(3,0,2):(1,3,4)})
        a.start(t)
        for d,b in enumerate((3,0,2)):
            before = (d,0)
            self.assertEqual(a.choose(t,before,4-d), (0,b))
            self.assertEqual((a.last['skill'],a.last['origin']), ('3.0.2',[1,3,4]))
            a.observe(t,before,(0,b),(d+1,0),False)

    def test_public_wire_guard_is_acquired_from_matched_failure_and_release(self):
        a = Controller("baby")
        t = task(((1,1),(2,0)),((0,1),),(1,))
        a.start(t)
        a.observe(t,(0,2),(1,1),(0,2),True)
        self.assertNotIn((2,0),a.cells[2])
        a.observe(t,(3,2),(1,1),(3,3),True)
        self.assertEqual(a.gate[2],[1,0])
        a.start(t)
        self.assertEqual(a.choose(t,(0,2),12)[0],0)
        self.assertEqual(a.choose(t,(0,1),12)[0],1)

    def test_no_phase_identifier_and_scrambled_addresses_stay_equivariant(self):
        for method in METHODS:
            a = Controller(method)
            feed_script(a,(4,2),(1,3,0))
            models = [deepcopy(a),deepcopy(a)]
            orders = [task(((4,2),(1,1)),(),(0,)), task(((1,1),(4,2)),(),(1,))]
            snapshots=[m.learned_state() for m in models]
            for m,t in zip(models,orders):
                m.start(t)
            for direction,dial in enumerate((0,1,2)):
                states = [(dial,0),(0,dial)]
                choices=[m.choose(t,s,6-dial) for m,t,s in zip(models,orders,states)]
                self.assertEqual(choices[0][1],choices[1][1])
                for j,(m,t,s,(i,b)) in enumerate(zip(models,orders,states,choices)):
                    self.assertEqual(j,i)
                    next_state=list(s)
                    next_state[i]+=1
                    m.observe(t,s,(i,b),tuple(next_state),False)
            self.assertEqual(snapshots,[m.learned_state() for m in models])

    def test_counterexample_invalidates_one_cell_releases_bound_procedure(self):
        a=Controller("baby")
        feed_script(a,(0,0),(3,0,2))
        feed_script(a,(0,1),(3,0,2))
        t = task()
        a.start(t)
        action=a.choose(t,(0,),10)
        self.assertEqual(action,(0,3))
        self.assertEqual(a.last['mode'],'procedure')
        a.observe(t,(0,),action,(0,),True)
        self.assertTrue(a.last_update['revision'])
        self.assertNotIn(0,a.bound)
        self.assertNotEqual(a.choose(t,(0,),9),action)
        self.assertEqual(a.cells[0][(0,1)].allowed,8)
        self.assertEqual(a.cells[1][(0,0)].allowed,1)
        restored=pickle.loads(pickle.dumps(a))
        self.assertEqual(a.learned_state(),restored.learned_state())
        self.assertEqual(a.choose(t,(0,),9),restored.choose(t,(0,),9))

    def test_public_dependency_surface(self):
        tree=ast.parse((Path(__file__).parent/'learner.py').read_text(encoding='utf8'))
        self.assertEqual({node.module for node in ast.walk(tree) if isinstance(node,ast.ImportFrom)},
                         {'dataclasses','math','collections'})
