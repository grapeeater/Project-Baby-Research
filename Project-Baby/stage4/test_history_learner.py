import pickle
import unittest
from itertools import product
from collections import Counter

import numpy as np
from .history_learner import HistoryLearner, bank, bank_bytes, plan, words


def evaluate(table, labels, w):
    index=0
    for button in w:
        index=table[index][button]
    return labels[index]


class HistoryLearnerTests(unittest.TestCase):
    def test_canonical_binary_grammar_against_all_labeled_tables(self):
        # Independent enumeration starting from both possible rooted states.
        # Lengths 0..3 distinguish all binary machines in this comparison.
        menu=words(3)
        truth=set()
        for flat in product(range(2),repeat=6):
            rows=[flat[:3],flat[3:]]
            for start in (0,1):
                for outputs in product((0,1),repeat=2):
                    def run(w):
                        q=start
                        for a in w:
                            q=rows[q][a]
                        return outputs[q]
                    truth.add(bytes(run(word) for word in menu))
        _,_,sizes,answers,lookup,_=bank()
        actual={bytes(int(answers[lookup[w],h]) for w in menu)
                for h in np.flatnonzero(sizes<=2)}
        self.assertEqual(actual,truth)
        self.assertEqual(len(actual),len(np.flatnonzero(sizes<=2)))
        self.assertLess(bank_bytes(),16_000_000)

    def test_version_weights_and_entropy_queries(self):
        m=HistoryLearner("version")
        tables,labels,size,answers,lookup,priors=bank()
        for n in (1,2,3):
            self.assertAlmostEqual(np.count_nonzero(size==n)*priors[n],1/3)
        self.assertEqual(m.choose_query(words(2),5),())
        m.observe((),1)
        self.assertTrue(all(labels[m.alive,0]==1))
        model_ids=np.flatnonzero((size<=2)&(labels[:,0]==1))
        m.alive=model_ids.astype(np.int32)
        w=(0,2,1,2,0,2)
        bits=[evaluate(tables[i],labels[i],w) for i in m.alive]
        weights=[priors[size[i]] for i in m.alive]
        self.assertAlmostEqual(m._exact_probability(w),sum(p*b for p,b in zip(weights,bits))/sum(weights))
        restored=pickle.loads(pickle.dumps(m,protocol=5))
        self.assertTrue(restored.alive.flags.owndata)
        self.assertEqual(m.learned_state(),restored.learned_state())
        self.assertEqual(m.choose_query(words(3),3),restored.choose_query(words(3),3))

    def test_observation_table_infers_three_states_by_a_real_counterexample(self):
        # Histories at states 0 and 1 have the same current output. One more
        # press reveals which hidden history had preceded it.
        table=((1,0,0),(2,0,0),(0,2,2))
        outputs=(0,0,1)
        a=HistoryLearner("residual")
        budget=140
        while True:
            q=a.choose_query(words(4),budget)
            if q is None:
                break
            self.assertNotIn(q,a.obs)
            self.assertLessEqual(len(q)+1,budget)
            a.observe(q,evaluate(table,outputs,q))
            budget-=len(q)+1
        before=a.learned_state()
        self.assertTrue(a.counterexamples)
        self.assertTrue(any(suffix for suffix in a.E))
        self.assertEqual(len(a.hypothesis[1]),3)
        self.assertEqual([a.predict(w) for w in words(6)],
                         [evaluate(table,outputs,w) for w in words(6)])
        self.assertEqual(a.learned_state(),before)

    def test_unknown_suffix_cell_does_not_force_an_extra_state(self):
        a=HistoryLearner("residual")
        a.S=[(),(0,),(1,)]
        a.E=[(),(2,)]
        a.obs={():0,(2,):1,(0,):0,(1,):1}
        _,rows=a._representatives()
        self.assertEqual(len(rows),2)
        self.assertIn((0,1),rows)

    def test_joint_plan_needs_both_predictions(self):
        class Model:
            def __init__(self,condition):
                self.condition=condition
            def predict(self,w):
                return int(self.condition(w))
        m=[Model(lambda w:len(w)>0 and w[0]==0),Model(lambda w:len(w)>0 and w[-1]==1)]
        self.assertEqual(plan(m,(1,1),2),(0,1))
        self.assertIsNone(plan(m,(1,1),1))
        self.assertEqual(plan(m,(0,0),0),())
