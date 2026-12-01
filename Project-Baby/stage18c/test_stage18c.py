"""py -3.12 -m unittest stage18c.test_stage18c    (the lifetime test takes about a minute)"""
import unittest

from stage12.learner import Choices
from stage18.run import Truth, scene_for, train
from stage18b import study
from stage18b.facts import facts_of, is_false
from stage18c.learner import Contextual, disputed

A, B = (0, 1, 2), (3, 2, 1)


def memory(*laws):
    contexts = []
    for law in laws:
        context = Choices()
        context.own = {key: 1 << choice for key, choice in law.items()}
        contexts.append(context)
    return dict(contexts=contexts)


class Disputed(unittest.TestCase):
    core = memory({(0, A): 1, (1, B): 2})

    def test_agreement_and_new_situations_are_not_a_dispute(self):
        self.assertFalse(disputed(self.core, memory({(0, A): 1, (1, B): 2, (0, B): 3})))

    def test_a_second_law_that_differs_is_a_dispute(self):
        self.assertTrue(disputed(self.core, memory({(0, A): 1}, {(0, A): 3})))

    def test_a_choice_not_yet_narrowed_to_one_is_not_a_dispute(self):
        view = memory({})
        view["contexts"][0].own = {(0, A): 0b1100}
        self.assertFalse(disputed(self.core, view))

    def test_either_established_law_will_do(self):
        core = memory({(0, A): 1}, {(0, A): 2})
        self.assertFalse(disputed(core, memory({(0, A): 2})))
        self.assertTrue(disputed(core, memory({(0, A): 3})))


class FailedLifetime(unittest.TestCase):
    def test_nothing_false_is_established_in_the_lifetime_that_failed(self):
        """q7+q8+q9+q10, seed 99006: Stage XVIII-b established a D rule in A's memory."""
        worlds, labels, _, _ = study.four("sealed", ["q7", "q8", "q9", "q10"], 99006)
        truths = [Truth(w) for w in worlds]
        learner = Contextual("baby")
        seen = [set() for _ in worlds]
        for visit, w in enumerate((0, 1, 2, 0, 3)):
            for index in range(120):
                train(learner, worlds[w], scene_for(worlds[w], labels[w], 99006, visit, index),
                      seen[w])
                for core in learner.core:
                    facts = facts_of(core)
                    self.assertEqual(min(sum(is_false(t, f) for f in facts)
                                         for t in truths), 0, f"visit {visit} task {index}")
        self.assertGreater(len(facts_of(learner.core[0])), 1000)   # not by knowing nothing


if __name__ == "__main__":
    unittest.main()
