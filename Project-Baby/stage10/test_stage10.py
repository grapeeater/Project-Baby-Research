import pickle
import unittest

from stage10.env import CONDITIONS, FAMILIES, MAX_ACTIONS, Episode, Scene, World
from stage10.learner import Contradiction, Knowledge, Learner, bit
from stage10.study import describe, run_episode, run_lifetime
from stage10.verify import check_row, normal


class WorldTest(unittest.TestCase):
    def test_scenes_exist_and_change_matters_only_to_changed_values(self):
        for family in FAMILIES:
            for seed in (10001, 10007):
                world = World(family, seed)
                step = world.step_changed
                self.assertNotEqual(world.a.choice[step], world.b.choice[step])
                for i in range(30):
                    for marking in world.scene("unaffected", i).targets:
                        self.assertEqual(world.a.right(step, marking), world.b.right(step, marking))
                    for marking in world.scene("layout", i).targets[:1]:
                        self.assertIn(marking, set(world.held_out) | set(world.pairs))
                    self.assertFalse(set(world.scene("train", i).targets) & set(world.held_out))

    def test_independent_physics_agrees_with_a_real_run(self):
        for family in FAMILIES:
            world = World(family, 10002)
            learner = Learner("baby")
            for i in range(10):
                scene = world.scene("train", i)
                row = run_episode(learner, scene, world.a, MAX_ACTIONS)
                row.update(describe(scene, world.a))
                check_row(family, normal(row))

    def test_blocked_target_does_not_advance(self):
        world = World("bench", 10003)
        law = world.a
        scene = world.scene("combo", 0)
        episode = Episode(scene, law)
        goal = scene.goals[0]
        self.assertTrue(episode.blocked(goal))
        self.assertFalse(episode.step(("press", goal, law.right(0, scene.targets[goal]))))


class LearnerTest(unittest.TestCase):
    def test_contradiction_is_raised_not_silently_stored(self):
        know = Knowledge()
        know.advanced(0, (1, 2), 3, 1, 0)
        with self.assertRaises(Contradiction):
            know.advanced(0, (1, 2), 2, 1, 1)
        self.assertEqual(know.violations(), 0)

    def test_stored_rules_never_contradict_their_evidence(self):
        for family in FAMILIES:
            for condition in CONDITIONS:
                _, run = run_lifetime((family, condition, 10004, "baby"))
                self.assertEqual(run["violations"], 0)

    def test_violation_checker_detects_a_tampered_rule(self):
        know = Knowledge()
        know.advanced(0, (1, 2), 3, 1 | bit(0, 0), 0)
        know.choice[0, (1, 2)] = 1
        self.assertGreater(know.violations(), 0)

    def test_blank_forgets_and_checkpoint_round_trips(self):
        world = World("yard", 10005)
        blank, baby = Learner("blank"), Learner("baby")
        for i in range(5):
            run_episode(blank, world.scene("train", i), world.a, MAX_ACTIONS)
            run_episode(baby, world.scene("train", i), world.a, MAX_ACTIONS)
        self.assertLess(len(blank.know.choice), len(baby.know.choice))
        copy = pickle.loads(pickle.dumps(baby))
        self.assertEqual(copy.know.choice, baby.know.choice)
        self.assertEqual(copy.know.gate, baby.know.gate)


if __name__ == "__main__":
    unittest.main()
