import unittest

from stage17.devlocks import locked
from stage17.learner import Planning
from stage18.run import Truth, false_in, scene_for, train
from stage18b import measure
from stage18b.facts import Stream, facts_of, is_false, unpack
from stage18b.learner import MATURE, Verified


def lifetime(learner, rules, name, seed, count, phase=0):
    return [train(learner, rules, scene_for(rules, name, seed, phase, index), set())
            for index in range(count)]


class Stage18b(unittest.TestCase):
    def test_one_world_acts_as_before(self):
        rules = locked("alpha", 72001)
        old, new = Planning("baby"), Verified("baby")
        a = lifetime(old, rules, "alpha", 5, 60)
        b = lifetime(new, rules, "alpha", 5, 60)
        self.assertEqual([r["log"] for r in a], [r["log"] for r in b])
        self.assertEqual(len(new.worlds), 1)
        self.assertEqual(old.relations.yes, new.relations.yes)

    def test_established_is_true_and_a_part_of_what_she_acts_on(self):
        rules = locked("alpha", 72001)
        learner = Verified("baby")
        lifetime(learner, rules, "alpha", 5, 60)
        core = learner.core[0]
        self.assertGreaterEqual(learner._verified(core), MATURE)
        self.assertEqual(false_in(Truth(rules), core), 0)
        self.assertLessEqual(core["relations"].yes, learner.worlds[0]["relations"].yes)

    def test_a_few_tasks_establish_nothing(self):
        learner = Verified("baby")
        lifetime(learner, locked("alpha", 72001), "alpha", 5, 5)
        self.assertEqual(facts_of(learner.core[0]), set())
        self.assertGreater(len(facts_of(learner.worlds[0])), 0)

    def test_another_world_does_not_enter_established_knowledge(self):
        first, second = locked("alpha", 72001), locked("k1", 72001)
        truths = [Truth(first), Truth(second)]
        learner = Verified("baby")
        lifetime(learner, first, "alpha", 5, 60)
        lifetime(learner, second, "k1", 5, 60, phase=1)
        for memory in learner.established():
            self.assertEqual(min(false_in(t, memory) for t in truths), 0)

    def test_recorded_facts_are_judged_as_the_learner_facts_are(self):
        rules, other = locked("alpha", 72001), locked("k1", 72001)
        learner = Verified("baby")
        lifetime(learner, rules, "alpha", 5, 40)
        for truth in (Truth(rules), Truth(other)):
            self.assertEqual(sum(is_false(truth, f) for f in facts_of(learner.worlds[0])),
                             false_in(truth, learner.worlds[0]))

    def test_recorded_changes_rebuild_the_facts(self):
        steps = [{"0": {("ry", 1)}}, {"0": {("ry", 1), ("rn", 2)}, "1": {("ly", 3)}},
                 {"1": {("ly", 3)}}]
        stream = Stream()
        changes = [stream.step(step) for step in steps]
        self.assertEqual([{k: set(v) for k, v in now.items()} for now in unpack(changes)], steps)

    def test_transfer_rule(self):
        base = dict(measurable=True, her=0.09, her_low=0.01, truth=0.10)
        self.assertTrue(measure.transfer_passes(base))
        self.assertFalse(measure.transfer_passes(dict(base, her=0.079)))
        self.assertFalse(measure.transfer_passes(dict(base, her_low=0.0)))
        self.assertFalse(measure.transfer_passes(dict(base, measurable=False)))

    def test_approved_thresholds(self):
        """The registered numbers, applied by the code that judges the run."""
        def traces(bad, total):
            clean = {key: [0] for key in ("established", "supposed", "failed", "wasted_failed",
                                          "wasted_needless", "facts_established", "facts_held")}
            clean.update(success=[1], visit=[0])
            return [dict(clean, established=[int(i < bad)]) for i in range(total)]

        def rows(total):
            exam = dict(share=1.0)
            visits = [dict(exams={"0": exam}, core_exams={"0": exam}) for _ in range(5)]
            return [dict(kind="twin", visits=visits) for _ in range(total)]

        for bad, passes in ((3, True), (4, False)):          # of 48: 3 is within 1 in 16
            checks = measure.switching_rows(rows(48), traces(bad, 48))[1]
            self.assertEqual(checks["P10_twin"], passes)
        self.assertEqual(measure.WORLDS_NEEDED, 8)
        self.assertNotIn("P11_switching_from_birth", checks)


if __name__ == "__main__":
    unittest.main()
