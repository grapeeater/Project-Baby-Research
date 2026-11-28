import unittest
from types import SimpleNamespace

from stage4.history_learner import bank
from .verify import check_interface, diagnose_board


class ConsistencyAuditTests(unittest.TestCase):
    def model(self, paid, ids, fallback=()):
        return SimpleNamespace(method="corrected", obs=paid, learned_state=lambda:dict(
            surviving_ids=ids, fallback_machines=fallback))

    def test_direct_rule_check_rejects_cache_masked_contradiction(self):
        _,labels,*_ = bank()
        opposite = int(next(i for i in range(len(labels)) if labels[i,0]==1))
        model = self.model({():0},[opposite])
        model.predict = lambda word:0
        with self.assertRaisesRegex(ValueError,"contradicting"):
            diagnose_board(model,[dict(word=[],bit=0)],[])

    def test_open_size_rule_check_rejects_conflicting_backup(self):
        fallback = [(((0,0,0),),(0,)), (((0,0,0),),(1,))]
        model = self.model({():1},[],fallback)
        with self.assertRaisesRegex(ValueError,"contradicting"):
            diagnose_board(model,[dict(word=[],bit=1)],[])

    def test_partial_consistent_committee_cannot_hide_competing_explanations(self):
        with self.assertRaisesRegex(ValueError,"discarded"):
            diagnose_board(self.model({},[0]),[],[])

    def test_audit_disallows_empty_committee(self):
        with self.assertRaisesRegex(ValueError,"Empty"):
            diagnose_board(self.model({},[]),[],[])

    def test_interface_has_no_private_dependencies(self):
        self.assertNotIn("stage5.world",check_interface())
