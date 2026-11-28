"""These tests use alpha and beta only. They never import the sealed family."""
import json
import pickle
import tempfile
import unittest
from pathlib import Path
from random import Random

from stage11.env import MAX_ACTIONS, Episode, build_scene, check_family, closure
from stage11.families import Alpha, Beta
from stage11.learner import Choices, Learner, Relations, pair_bit
from stage11.study import probe_scene, run_episode, run_lifetime, training_scene
from stage11.verify import check_file, check_row, needed


def normal(value):
    return json.loads(json.dumps(value))


class WorldTest(unittest.TestCase):
    def test_families_meet_the_interface(self):
        for cls in (Alpha, Beta):
            self.assertEqual(check_family(cls, range(30001, 30013)), [])

    def test_scene_depth_blocking_and_traps(self):
        for cls in (Alpha, Beta):
            family = cls(30001)
            for depth in (3, 4, 5):
                scene = build_scene(family, Random(depth), depth, trap=True)
                self.assertEqual(len(closure(family, scene.targets, scene.goals)), depth)
                episode = Episode(family, scene, False)
                goal = scene.goals[0]
                self.assertTrue(episode.blocked(goal))
                self.assertFalse(episode.step((goal, family.right(False, 0, scene.targets[goal]))))

    def test_probes_are_new_sets(self):
        family = Alpha(30002)
        seen = {needed(family, s.targets, s.goals)
                for s in (training_scene(family, "alpha", 30002, i) for i in range(150))}
        for i in range(20):
            scene = probe_scene(family, "alpha", 30002, "compose", i, seen)
            self.assertNotIn(needed(family, scene.targets, scene.goals), seen)


class LearnerTest(unittest.TestCase):
    def test_prerequisite_facts_settle_from_disjunctions(self):
        relations = Relations()
        a, b = pair_bit((0, 0, 0), (1, 0, 0)), pair_bit((0, 0, 0), (2, 0, 0))
        relations.one_of(a | b)
        self.assertEqual(relations.yes, 0)
        relations.deny(a)
        self.assertEqual(relations.yes, b)

    def test_one_context_for_conventional_and_checkpoint_round_trip(self):
        family = Beta(30003)
        for arm in ("conventional", "baby"):
            learner = Learner(arm)
            for i in range(80):
                scene = training_scene(family, "beta", 30003, i)
                run_episode(learner, family, scene, i >= 40, MAX_ACTIONS)
            copy = pickle.loads(pickle.dumps(learner))
            self.assertEqual(copy.relations.no, learner.relations.no)
            self.assertEqual([c.own for c in copy.contexts], [c.own for c in learner.contexts])
            if arm == "conventional":
                self.assertEqual(len(learner.contexts), 1)
            else:
                self.assertGreater(len(learner.contexts), 1)

    def test_scores_stay_within_what_was_recorded(self):
        choices = Choices()
        choices.record(0, (1, 2, 3), 2, True)
        self.assertGreater(choices.scores(0, (1, 2, 3))[2], 0.99)


class VerifierTest(unittest.TestCase):
    def test_replay_catches_false_claims(self):
        family = Alpha(30004)
        scene = training_scene(family, "alpha", 30004, 0)
        row = normal(run_episode(Learner("baby"), family, scene, False, MAX_ACTIONS))
        check_row(family, row)
        for key, value in (("success", not row["success"]), ("shortest", row["shortest"] + 2)):
            with self.assertRaises(AssertionError):
                check_row(family, {**row, key: value})
        flipped = [list(a) for a in row["log"]]
        flipped[0][2] = 1 - flipped[0][2]
        with self.assertRaises(AssertionError):
            check_row(family, {**row, "log": flipped})

    def test_full_check_of_one_lifetime_and_a_doctored_log(self):
        import gzip
        _, data = run_lifetime(("alpha", "alternate", 30005, "baby"))
        data.pop("checkpoint")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.json.gz"
            with gzip.open(path, "wt") as handle:
                json.dump(data, handle)
            self.assertEqual(check_file(path)["false_rules"], 0)
            row = next(e for e in data["episodes"] if any(not a[2] for a in e["log"])
                       and e["solved"])
            row["log"] = [a for a in row["log"] if a[2]]
            row["success"] = True
            with gzip.open(path, "wt") as handle:
                json.dump(data, handle)
            with self.assertRaises(AssertionError):
                check_file(path)


if __name__ == "__main__":
    unittest.main()
