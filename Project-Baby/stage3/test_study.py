from copy import deepcopy
import pickle
import unittest

from .effects import classify
from .study import P, branches, branch_key, job, worker_policy
from .test_world import MirroredPrivateModes
from .world import World


class StudyTests(unittest.TestCase):
    def test_information_clamp_through_complete_runner(self):
        # Different private rules and unselected outcomes can coexist with
        # exactly the same public history on the complete Stage III job loop.
        seed = -1250
        worlds = [World(seed), MirroredPrivateModes(seed)]
        agents = [worker_policy("baby"), worker_policy("baby")]
        for i in range(48):
            left, right = [w.round("stream","coupled",i) for w in worlds]
            self.assertNotEqual(left.probabilities,right.probabilities)
            right._bench = left._bench.copy()
            right._correct = left._correct.copy()
            traces = [job(a,ep) for a,ep in zip(agents,(left,right))]
            for record in traces:
                record.pop("decision_ns")
                record.pop("learn_ns")
            self.assertEqual(traces[0],traces[1])
        self.assertEqual(pickle.dumps(agents[0]),pickle.dumps(agents[1]))

    def test_counterfactual_does_not_touch_main_policy_or_sample(self):
        world, agent = World(-4456), worker_policy("baby")
        for i in range(P["jobs"]):
            before = deepcopy(agent)
            episode = world.round("parcel","coupled",i)
            got = job(agent,episode)
            if got["probes"]:
                main_state = pickle.dumps(agent)
                alternate = job(before,world.round("parcel","coupled",i),omit=True)
                self.assertEqual(pickle.dumps(agent),main_state)
                self.assertEqual(alternate["fee"],0.)
                self.assertEqual(alternate["probes"],[])
                self.assertEqual(len(alternate["changes"]),1)
                self.assertEqual(len(got["changes"]),len(got["probes"])+1)
                self.assertAlmostEqual(got["fee"],episode.task.probe_fee*len(got["probes"]))
                break
        else:
            self.fail("Expected a real purchase in this fixed fixture")

    def test_retention_forks_and_evaluation_budget(self):
        available=set()
        for domain,label,condition,length,parent in branches():
            if parent is not None:
                self.assertIn(parent,available)
            key=branch_key(domain,label)
            self.assertNotIn(key,available)
            available.add(key)
            if label.startswith("retention"):
                self.assertEqual((domain,condition,length),("parcel","retention",64))
        self.assertEqual(len(available),12)
        self.assertEqual(sum(b[3] for b in branches()),1728)
        self.assertEqual(len(set(P["worlds"])),12)
        self.assertNotIn(P["development_seed"],P["worlds"])

    def test_signed_effect_and_action_evidence(self):
        self.assertEqual(classify(1.2,0),"beneficial")
        self.assertEqual(classify(-.02,0),"wasteful")
        self.assertEqual(classify(-.02,1),"harmful")
        self.assertEqual(classify(-1e-14,1),"tie")


if __name__=="__main__":
    unittest.main()
