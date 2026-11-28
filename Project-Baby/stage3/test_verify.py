from copy import deepcopy
from pathlib import Path
import json
import pickle
import tempfile
import unittest

from .study import job, worker_policy
from .verify import canonical, replay, restore
from .world import World


class EvidenceAuditTests(unittest.TestCase):
    def setUp(self):
        # A separate fixture outside both developmental and official seed sets.
        self.seed=-71028
        self.world=World(self.seed)

    def recorded(self):
        actual=worker_policy("baby")
        ep=self.world.round("parcel","source",0)
        data=dict(seed=self.seed,method="baby",domain="parcel",condition="source",job=0,**job(actual,ep))
        return actual,json.loads(json.dumps(data))

    def test_detached_replay_and_checkpoint(self):
        actual,trace=self.recorded()
        copy=worker_policy("baby")
        replay(copy,trace,self.world.round("parcel","source",0))
        self.assertEqual(canonical(actual),canonical(copy))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"saved.pkl"
            path.write_bytes(pickle.dumps(actual,protocol=5))
            self.assertEqual(canonical(copy),canonical(restore(path)))

    def test_counterfeit_net_fee_and_public_side_channel_detected(self):
        _,trace=self.recorded()
        for field in ("net","fee","public","learning","first_reason"):
            with self.subTest(field=field):
                bad=deepcopy(trace)
                if field in ("net","fee"):
                    bad[field]+=.5
                elif field=="public":
                    bad[field]["condition"]="source"
                elif field=="learning":
                    bad[field]["updated"]=True
                else:
                    bad[field]["horizon"]+=2
                with self.assertRaises(ValueError):
                    replay(worker_policy("baby"),bad,self.world.round("parcel","source",0))


if __name__=="__main__":
    unittest.main()
