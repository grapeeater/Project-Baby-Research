import ast
from copy import deepcopy
from itertools import product
from pathlib import Path
import pickle
import unittest

import numpy as np
from stage2.policy import GRID, Policy as StageTwo
from stage2.public import Option
from stage3.policy import BLOCK, Controller, Prospect, Ridge
from stage3.world import Task


def menu(price=.01, right=.04, labels=("u","v")):
    return Task((Option(labels[0],0.), Option(labels[1],right)), price, 1., "batch")


def finish_job(a, task, result=.42):
    chosen, reason = a.begin(task)
    if chosen is not None:
        a.observe(chosen, False)
        second,_ = a.second(task,chosen,False)
        if second is not None:
            a.observe(second,True)
    ix,_ = a.route(task)
    a.observe(task.options[ix].badge,True)
    return reason,a.finish(result)


class PlanningTests(unittest.TestCase):
    def test_all_horizon_and_diagnostic_values_by_latent_atom_enumeration(self):
        task = menu()
        agent = Prospect("baby",17)
        agent.observe("u",True)
        agent.tick += 1
        agent.observe("v",False)
        atoms=[]
        for k,(h,w) in enumerate(zip(agent.hazards,agent.weights)):
            for i,j in product(range(len(GRID)),repeat=2):
                weight = w*agent._rows("u")[k][i]*agent._rows("v")[k][j]
                atoms.append((weight,(GRID[i],GRID[j]),h))
        def value(atoms,horizon):
            choices=[]
            for i,current in enumerate(task.options):
                total=sum(w*(q[i]-current.fee) for w,q,h in atoms)
                for outcome in (False,True):
                    branches=[(w*(q[i] if outcome else 1-q[i]),q,h) for w,q,h in atoms]
                    for delay in range(1,horizon):
                        total+=max(sum(w*(.5+(q[j]-.5)*(1-h)**delay - follow.fee)
                                       for w,q,h in branches) for j,follow in enumerate(task.options))
                choices.append(total)
            return max(choices)
        effects=[]
        for horizon in (1,2,5):
            agent.horizon=horizon
            _,why=agent.test_choice(task,("u","v"))
            base=value(atoms,horizon)
            for i,candidate in enumerate(why["candidates"]):
                earned=sum(value([(w*(q[i] if y else 1-q[i]),q,h) for w,q,h in atoms],horizon)
                           for y in (False,True))-base
                self.assertAlmostEqual(earned,candidate["expected_benefit"])
            effects.append(why["expected_benefit"])
        # A clean symmetric prior supplies a price between the two valuations.
        agent=Prospect("baby",17)
        threshold=menu(price=.105)
        agent.horizon=1
        self.assertIsNone(agent.test_choice(threshold,("u","v"))[0])
        agent.horizon=5
        self.assertIsNotNone(agent.test_choice(threshold,("u","v"))[0])

    def test_conditional_cross_check_switches_on_real_first_outcome(self):
        t = menu(.001)
        a = Controller("untrained",44)
        # Fix the routine mid-block; test both child observations independently.
        a.jobs=1
        a.strategy="cross_close"
        badge,_=a.begin(t)
        self.assertEqual(badge,"u")
        for passed,expected in ((False,"v"),(True,None)):
            child=deepcopy(a)
            child.observe(badge,passed)
            selected,_=child.second(t,badge,passed)
            self.assertEqual(selected,expected)
            with self.assertRaises(ValueError):
                child.second(t,badge,passed)

    def test_stage_two_controls_match_literal_calls(self):
        for method,original in (("stage2_baby","baby"),("stage2_adaptive","adaptive")):
            wrapped, legacy = Controller(method,72), StageTwo(original,72)
            for i in range(30):
                task=menu(price=(.003,.018,.08)[i%3])
                badge,_=wrapped.begin(task)
                self.assertEqual(badge,legacy.begin(task)[0])
                if badge is not None:
                    y=i%4!=0
                    wrapped.observe(badge,y)
                    legacy.observe(badge,y)
                    self.assertIsNone(wrapped.second(task,badge,y)[0])
                ix,_=wrapped.route(task)
                self.assertEqual(ix,legacy.route(task)[0])
                chosen=task.options[ix].badge
                wrapped.observe(chosen,i%3!=0)
                legacy.observe(chosen,i%3!=0)
                wrapped.finish(.123)
                self.assertEqual(legacy.meta(),wrapped.base.meta())


class LearningTests(unittest.TestCase):
    def test_incremental_regression_matches_independent_batch_solution(self):
        x=np.array([[1,.4],[1,-.8],[1,0],[1,.9]])
        y=np.array([.3,-.1,.4,.55])
        fitted=Ridge(2)
        for row,result in zip(x,y):
            fitted.update(row,result)
        expected=np.linalg.solve(np.eye(2)+x.T@x,x.T@(y-.5))
        np.testing.assert_allclose(fitted.coef,expected)
        np.testing.assert_allclose(fitted.inverse,np.linalg.inv(np.eye(2)+x.T@x))

    def test_updates_use_only_executed_strategy_and_complete_block(self):
        for method in ("baby","linucb","no_context","one_step"):
            a=Controller(method,890)
            b=Controller(method,890)
            for i in range(BLOCK):
                ra,ua=finish_job(a,menu(),.7)
                rb,ub=finish_job(b,menu(),-.3)
                self.assertEqual(ra,rb)
                self.assertEqual(i==BLOCK-1,ua["updated"])
            arm=ra["strategy"]
            self.assertAlmostEqual(.7,ua["block_return"])
            self.assertAlmostEqual(-.3,ub["block_return"])
            self.assertGreater(ua["prediction_after"],ub["prediction_after"])
            self.assertEqual(sum(a.counts.values()),1)
            self.assertEqual(a.counts[arm],1)
            if method=="linucb":
                self.assertTrue(all((m.coef==0).all() for s,m in a.models.items() if s!=arm))
            self.assertEqual(a.base.badges,b.base.badges)
            self.assertEqual(a.base.meta(),b.base.meta())

    def test_reset_and_checkpoint_keep_public_context_and_beliefs(self):
        a=Controller("baby",42)
        for i in range(16):
            finish_job(a,menu(),i/16)
        restored=pickle.loads(pickle.dumps(a))
        self.assertTrue(restored.block_feature.flags.owndata)
        self.assertTrue(all(matrix.flags.owndata for model in restored.models.values()
                            for matrix in (model.coef,model.inverse)))
        b=deepcopy(a)
        b.reset_strategy()
        self.assertEqual(b.base.badges,a.base.badges)
        self.assertEqual(b.recent_error,a.recent_error)
        self.assertEqual(a.meta_rng.getstate(), b.meta_rng.getstate())
        self.assertEqual(a.base.rng.getstate(), b.base.rng.getstate())
        self.assertEqual(b.jobs,16)
        self.assertEqual(sum(b.counts.values()),0)
        self.assertTrue((b.models["shared"].coef==0).all())
        self.assertGreater(np.linalg.norm(a.models["shared"].coef),0.)
        self.assertEqual(finish_job(a,menu(labels=("s","t"))),finish_job(restored,menu(labels=("s","t"))))
        with self.assertRaises(ValueError):
            a.reset_strategy()

    def test_strategy_features_ignore_spelling_and_private_task_fields(self):
        a,b=Controller("baby",32),Controller("baby",32)
        for i in range(18):
            x,update=finish_job(a,menu(labels=("r8","z9")),.5)
            y,other=finish_job(b,menu(labels=("left","right")),.5)
            self.assertEqual((x["strategy"],x["context"],x["estimates"],update),
                             (y["strategy"],y["context"],y["estimates"],other))
        tree=ast.parse(Path(__file__).with_name("policy.py").read_text(encoding="utf8"))
        imports={n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}
        self.assertEqual(imports,{"math","random","stage2.policy"})


if __name__=="__main__":
    unittest.main()
