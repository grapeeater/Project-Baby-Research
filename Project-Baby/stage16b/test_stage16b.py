import unittest

from stage11.env import TUPLES
from stage11.families import Alpha
from stage16.study import family as used
from stage16b.eligibility import choices_expressible, compact_choice, prerequisite_expressible


class EligibilityTest(unittest.TestCase):
    def test_a_known_world_is_expressible(self):
        rules = Alpha(96001)
        self.assertTrue(prerequisite_expressible(rules))
        self.assertEqual(choices_expressible(rules), [])

    def test_a_lookup_on_two_values_plus_a_multiple_is_compact(self):
        self.assertTrue(compact_choice([(a * b + 3 * c) % 4 for a, b, c in TUPLES]))

    def test_a_choice_needing_all_three_values_at_once_is_not(self):
        self.assertFalse(compact_choice([(max(t) - min(t)) % 4 for t in TUPLES]))

    def test_an_either_or_prerequisite_is_not_expressible(self):
        self.assertFalse(prerequisite_expressible(used("h7", 95001)))


if __name__ == "__main__":
    unittest.main()
