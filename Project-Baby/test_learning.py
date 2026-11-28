"""Learning, input-boundary and recovery regressions on the development seed."""
import ast
import hashlib
import unittest
from pathlib import Path

import engine
import worlds
from accounting import resident_bytes
from common import State
from reference import solve


class LearningTests(unittest.TestCase):
    def test_blind_recovery_and_frozen_transfer(self):
        rules = worlds.Rules(41)
        learner = engine.make_agent('baby')

        def experiment(book, phase, split):
            rows = []
            for _, label, board, goal, bit in engine.episodes(worlds.boards(split,41,book),book,41,phase,1):
                ok, fee, _ = solve(book, board, goal, State(remaining=board.horizon))
                steps = list(engine.evaluate(learner,book,board,goal,bit))
                cost = sum(board.nodes[s.node].price for s,a,*_ in steps if a=='read')
                rows.append((ok,steps[-1][6],cost,fee))
            return rows

        def acquire(book, phase, count):
            changes = []
            for record in engine.exploration(41,phase,count,book):
                _, _, board, goal, state, action, emitted, _, _, score = record
                changes += learner.model.observe(board,goal,state,action,emitted,score)
            return changes

        self.assertTrue(all(score is None for _,score,_,_ in experiment(rules,'cold','train')))
        acquire(rules,'discover',384)
        before = learner.model.observations
        for domain in ('parcel','parser'):
            for ok,score,cost,fee in experiment(rules,domain,domain):
                self.assertIs(score, True if ok else None)
                if ok:
                    self.assertEqual(cost,fee)
        self.assertEqual(learner.model.observations,before)
        changed = rules.shifted()
        self.assertTrue(any(ok and score is None for ok,score,_,_ in experiment(changed,'early','drift')))
        stable = [learner.model.output_masks(g) for g in rules.goals]
        changes = acquire(changed,'adapt',96)
        self.assertTrue(any('contradicted' in msg for msg in changes))
        self.assertEqual(stable,[learner.model.output_masks(g) for g in rules.goals])
        self.assertTrue(all(score is (True if ok else None) for ok,score,_,_ in experiment(changed,'late','drift')))
        self.assertLess(resident_bytes(learner),16_000_000)

    def test_learner_import_boundary(self):
        allowed = {'collections','dataclasses','common','common','torch'}
        for file in ('brain.py','recurrent.py','common.py'):
            tree = ast.parse(Path(__file__).with_name(file).read_text(encoding='utf-8'))
            names = set()
            for item in ast.walk(tree):
                if isinstance(item, ast.ImportFrom):
                    names.add(item.module.split('.')[0])
                elif isinstance(item, ast.Import):
                    names.update(alias.name.split('.')[0] for alias in item.names)
            self.assertFalse(names-allowed)

    def test_undisclosed_bit_yields_identical_public_start(self):
        rules = worlds.Rules(41)
        learner = engine.make_agent('baby')
        for _,board in worlds.boards('parser',41,rules):
            for goal in rules.goals:
                start = State(remaining=board.horizon)
                events = []
                for bit in (0,1):
                    state,a,why,after,emission,done,score,ns = next(engine.evaluate(learner,rules,board,goal,bit))
                    events.append(engine.event('test','parser','anonymous','baby',0,goal,board,start,a,emission,
                                               after,done,score,why,[])['observation'])
                self.assertEqual(*events)
