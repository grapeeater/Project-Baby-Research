"""Mechanism tests for the final campaign corrections, on the traced look-alike lifetime
q9/q10/q11/q12, seed 990102, 45% agreement, where every learner raises a false alarm into its
original memory at task 485 (diagnostic/REPORT.md section 2). Used worlds only.

py -3.12 -m unittest stage18c.final.test_final
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "audit"))

import c_tests  # noqa: E402
from b_common import four, fam  # noqa: E402
from stage18b.learner import BAD  # noqa: E402
from stage18c.final.learner import Admitted, FixA, FixAB, FixB, FixB2  # noqa: E402
from stage18c.learner_fix import Fixed  # noqa: E402

KEY, SEED, SHARE = ["q9", "q10", "q11", "q12"], 990102, 0.45


def plan(d_tasks):
    worlds, labels, _, _ = four(KEY, SEED)
    near = c_tests.Near(worlds[0], fam(KEY[3], SEED), SHARE, f"{KEY[0]}/{KEY[3]}/{SEED}/{SHARE}")
    return [(worlds[0], labels[0], 120), (worlds[1], labels[1], 120), (worlds[2], labels[2], 120),
            (worlds[0], labels[0], 120), (near, f"{KEY[0]}~{SHARE}", d_tasks)]


def recording(base):
    class Recording(base):
        def __init__(self, arm="baby"):
            super().__init__(arm)
            self.alarms, self.leaves = [], []

        def _settle(self, index, tasks):
            search = self.searching
            returning = bool(search) and search["left"][0] == index
            side = search["left"][1] if returning else None
            before = search.get("before") if returning else None
            doubted = search.get("doubted", 0) if returning else 0
            old = list(self.pend[index])
            mark = len(self.events)
            super()._settle(index, tasks)
            if returning and "false alarm" in self.events[mark:]:
                self.alarms.append(dict(index=index, tasks=list(tasks), doubted=doubted, old=old,
                                        side=side, before=before, view=self.worlds[index],
                                        pend=list(self.pend[index])))

        def _leave(self, index):
            admitted = [e[0] for e in self.pend[index] if isinstance(e, Admitted)]
            super()._leave(index)
            self.leaves.append(dict(admitted=admitted, kept=[e[0] for e in self.pend[index]]))
    return Recording


class FalseAlarmFiling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {}
        for name, base in (("fix", Fixed), ("b", FixB), ("a", FixA), ("ab", FixAB),
                           ("b2", FixB2)):
            learner = recording(base)("baby")
            c_tests.live(learner, plan(12), SEED, "near")
            cls.runs[name] = learner

    def test_a_false_alarm_happens_in_every_learner(self):
        for name, learner in self.runs.items():
            self.assertTrue(learner.alarms, name)

    def test_v4_pro_takes_up_the_side_copy(self):
        for alarm in self.runs["fix"].alarms:
            self.assertIs(alarm["view"], alarm["side"])

    def test_b_never_takes_up_the_side_copy(self):
        for name in ("b", "ab", "b2"):
            for alarm in self.runs[name].alarms:
                self.assertIsNot(alarm["view"], alarm["side"])
                self.assertIsNotNone(alarm["before"])

    def test_b_files_no_contradicting_search_task(self):
        for name in ("b", "ab"):
            for alarm in self.runs[name].alarms:
                offered = {id(t) for t in alarm["tasks"][alarm["doubted"]:]}
                old = {id(e) for e in alarm["old"]}
                for entry in alarm["pend"]:
                    if id(entry) in old:
                        continue                  # filed while she was settled, kept as it was
                    self.assertIn(id(entry[0]), offered)
                    self.assertNotIn(entry[1], BAD)

    def test_b_keeps_the_pending_list_she_left_with(self):
        for name in ("b", "ab"):
            for alarm in self.runs[name].alarms:
                ids = [id(e) for e in alarm["pend"]]
                olds = [id(e) for e in alarm["old"]]
                head = [i for i in ids if i in set(olds)]
                # what she left with comes first, in order, only trimmed from the front
                self.assertEqual(ids[:len(head)], head)
                self.assertEqual(head, olds[len(olds) - len(head):])

    def test_b2_files_every_search_task_in_order_as_if_settled(self):
        for alarm in self.runs["b2"].alarms:
            offered = alarm["tasks"][alarm["doubted"]:]
            old = {id(e) for e in alarm["old"]}
            new = [e for e in alarm["pend"] if id(e) not in old]
            # every search task after the last contradicting one, in order; nothing else
            self.assertTrue(new or not offered)
            self.assertEqual([id(e[0]) for e in new], [id(t) for t in offered[len(offered) - len(new):]])
            if any(e[1] in BAD for e in new):
                self.assertIn(new[0][1], BAD)     # a contradicting task resets the list
                self.assertFalse(any(id(e) in old for e in alarm["pend"]))

    def test_a_marks_and_never_retains_admitted_entries(self):
        for name in ("a", "ab"):
            learner = self.runs[name]
            marked = sum(isinstance(e, Admitted) for a in learner.alarms for e in a["pend"])
            if name == "a":
                self.assertGreater(marked, 0)
            for leave in learner.leaves:
                kept = {id(t) for t in leave["kept"]}
                self.assertFalse(any(id(t) in kept for t in leave["admitted"]))


if __name__ == "__main__":
    unittest.main()
