import unittest
from random import Random

from stage11.env import Scene
from stage12 import study as xii
from stage12.learner import pair_id
from stage17 import tasks
from stage17.explore import family
from stage17.learner import Planning, Previous
from stage17.world import (Episode, Lockless, feasible, orderable, run_episode, shortest)


class Chain:
    """Choice = first value; a target needs those one lower in the first value with the same
    second; finishing a target locks those with the same first value and a higher third."""
    def right(self, changed, step, attrs):
        return attrs[0]

    def requires(self, target, other):
        return target[1] == other[1] and target[0] - other[0] == 1

    def locks(self, finished, other):
        return finished[0] == other[0] and other[2] > finished[2]


class WorldTest(unittest.TestCase):
    def test_finishing_a_target_locks_only_unfinished_ones(self):
        scene = Scene(((1, 0, 0), (1, 1, 1), (2, 2, 2)), (0,))
        episode = Episode(Chain(), scene)
        self.assertEqual(episode.step((0, 1)), (True, set(), set()))
        advanced, newly, spared = episode.step((0, 1))
        self.assertTrue(advanced)
        self.assertEqual((newly, spared), ({1}, {2}))
        self.assertFalse(episode.step((1, 1))[0])

    def test_the_order_decides_whether_a_task_can_be_finished(self):
        targets = ((2, 0, 0), (1, 0, 0), (1, 0, 3))
        self.assertTrue(feasible(Chain(), targets, 0))
        self.assertFalse(orderable({0: {1}, 1: {0}}))
        self.assertEqual(shortest(Chain(), Scene(targets, (0,))), 6)

    def test_seen_locks_are_stored_and_nothing_else(self):
        learner = Planning("baby")
        scene = Scene(((1, 0, 0), (1, 1, 1), (2, 2, 2)), (0,))
        learner.start(scene)
        learner.see_locks(0, {1}, {2})
        self.assertEqual(learner.locking.yes, {pair_id((1, 0, 0), (1, 1, 1))})
        self.assertEqual(learner.locking.no, {pair_id((1, 0, 0), (2, 2, 2))})

    def test_a_frozen_learner_stores_nothing(self):
        learner = Planning("baby")
        learner.frozen = True
        learner.start(Scene(((1, 0, 0), (1, 1, 1)), (0,)))
        learner.see_locks(0, {1}, set())
        self.assertEqual(learner.locking.yes, set())


class PreservationTest(unittest.TestCase):
    def lifetime(self, arm, name, seed, length):
        rules = Lockless(family(name, seed))
        learner = arm("baby")
        logs = []
        for index in range(length):
            scene = xii.training_scene(rules, name, seed, index)
            level = learner.level(scene)
            row = run_episode(learner, rules, scene, index >= 90, 80)
            learner.finish(level, row["solved"], len(scene.targets))
            logs.append(row["log"])
        return logs, learner.relations.yes, [c.own for c in learner.contexts]

    def test_without_locks_she_acts_exactly_as_before(self):
        for name in ("alpha", "g1", "k3"):
            self.assertEqual(self.lifetime(Planning, name, 73001, 140),
                             self.lifetime(Previous, name, 73001, 140), name)


class TaskTest(unittest.TestCase):
    def test_tasks_can_be_finished(self):
        rules = Chain()
        for make in (tasks.training, lambda r, g: tasks.long(r, g, 6, 2)):
            scene = make(rules, Random(1))
            if scene is not None:
                self.assertTrue(feasible(rules, scene.targets, scene.goals[0]))


if __name__ == "__main__":
    unittest.main()
