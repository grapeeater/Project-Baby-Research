"""py -3.12 -m unittest stage18c.test_branch    (about two minutes)

Checks the branching learner (`learner_branch.py`) against the three things it claims: it changes
nothing where no law is disputed, it establishes nothing false in the lifetime that failed Stage
XVIII-b while keeping the second law somewhere, and a law that really changed inside one world
survives a visit elsewhere - which the Stage XVIII-c learner's does not.
"""
import unittest

from stage11.env import MAX_ACTIONS
from stage12 import study as xii
from stage17.explore import family
from stage18.run import Truth, scene_for, train
from stage18b import study
from stage18b.facts import facts_of, is_false
from stage18b.learner import Verified
from stage18c.learner import Contextual
from stage18c.learner_branch import Branching

A, B = (0, 1, 2), (3, 2, 1)
FAILED_KEY, FAILED_SEED = ["q7", "q8", "q9", "q10"], 99006


def changed(rules):
    """The rules of a world after its own rule change, in the form Truth uses."""
    truth = Truth(rules)
    truth.right = {key: rules.right(True, *key) for key in truth.right}
    return truth


def worst(facts, truths):
    """A memory's run of facts judged by the world that explains them best (as Stage XVIII-b does)."""
    return min(sum(is_false(truth, fact) for fact in facts) for truth in truths)


class NoChangeWhereNoDispute(unittest.TestCase):
    def test_one_unchanged_world_learns_action_for_action_as_before(self):
        rules = family("alpha", 71101)
        old, new = Verified("baby"), Branching("baby")
        a_seen, b_seen = set(), set()
        for index in range(120):
            scene = xii.training_scene(rules, "alpha", 71101, index)
            a = train(old, rules, scene, a_seen)["log"]
            b = train(new, rules, scene, b_seen)["log"]
            self.assertEqual(a, b, f"task {index}")
        self.assertEqual(len(new.worlds), 1)
        self.assertEqual(new.events.count("branch"), 0)


class FailedLifetime(unittest.TestCase):
    """q7+q8+q9+q10, seed 99006: Stage XVIII-b established four rules of D's law in A's memory."""

    @classmethod
    def setUpClass(cls):
        cls.worlds, cls.labels, _, _ = study.four("sealed", FAILED_KEY, FAILED_SEED)
        cls.truths = [Truth(w) for w in cls.worlds]
        cls.learner = Branching("baby")
        seen = [set() for _ in cls.worlds]
        for visit, w in enumerate((0, 1, 2, 0, 3)):
            for index in range(120):
                train(cls.learner, cls.worlds[w],
                      scene_for(cls.worlds[w], cls.labels[w], FAILED_SEED, visit, index), seen[w])

    def test_nothing_false_is_established_at_any_task(self):
        for core in self.learner.core:
            self.assertEqual(worst(facts_of(core), self.truths), 0)

    def test_a_keeps_her_own_law(self):
        self.assertGreater(len(facts_of(self.learner.core[0])), 1000)      # not by knowing nothing
        self.assertEqual(sum(is_false(self.truths[0], f)
                             for f in facts_of(self.learner.core[0])), 0)

    def test_the_second_law_is_kept_somewhere(self):
        """D's rules are established, in a memory of their own: neither contamination nor loss."""
        self.assertGreater(len(self.learner.core), 1)
        kept = [f for core in self.learner.core[1:] for f in facts_of(core)
                if f[0] == "c" and is_false(self.truths[0], f) and not is_false(self.truths[3], f)]
        self.assertGreater(len(kept), 0)


class ChangedLawSurvivesAnotherWorld(unittest.TestCase):
    """90 tasks, the law changed for 90, another world for 60, then the changed law again for 30."""

    def run_plan(self, learner, upto=4):
        x, y = family("alpha", 71103), family("beta", 71103)
        plan = [(x, "alpha", False, 90), (x, "alpha", True, 90),
                (y, "beta", False, 60), (x, "alpha", True, 30)]
        number = 0
        for rules, name, is_changed, count in plan[:upto]:
            for _ in range(count):
                scene = xii.training_scene(rules, name, 71103, number)
                level = learner.level(scene)
                row = xii.run_episode(learner, rules, scene, is_changed, MAX_ACTIONS)
                learner.finish(level, row["solved"], len(scene.targets))
                number += 1

    @staticmethod
    def kept_from_the_changed_law(learner):
        was, now = Truth(family("alpha", 71103)), changed(family("alpha", 71103))
        return [f for core in learner.core for f in facts_of(core)
                if f[0] == "c" and is_false(was, f) and not is_false(now, f)]

    def test_the_changed_law_is_still_known_at_the_end(self):
        learner = Branching("baby")
        self.run_plan(learner)
        was, now = Truth(family("alpha", 71103)), changed(family("alpha", 71103))
        truths = [was, now, Truth(family("beta", 71103))]
        for core in learner.core:
            self.assertEqual(worst(facts_of(core), truths), 0)
        self.assertGreater(len(self.kept_from_the_changed_law(learner)), 0)
        self.assertEqual(learner.events.count("branch"), 1)

    def test_the_branching_learner_keeps_more_of_it_than_the_xviii_c_learner(self):
        """The cost the change removes, in one seed: after the changed world is left, `learner.py`
        keeps whatever happened to mature before the dispute barred the rest; the branching learner
        keeps the disputed law in a memory of its own. One seed is illustration only - the measured
        comparison is `dev_branch back` over seeds and world pairs."""
        kept = []
        for make in (Branching, Contextual):
            learner = make("baby")
            self.run_plan(learner, upto=3)
            kept.append(len(self.kept_from_the_changed_law(learner)))
        self.assertGreater(kept[0], kept[1])


if __name__ == "__main__":
    unittest.main()
