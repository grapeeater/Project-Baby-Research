import unittest
from unittest.mock import patch

import qualification
from common import Board, Node


class QualificationTests(unittest.TestCase):
    def test_exhaustive_one_node_counts(self):
        board = Board((Node("k", 1, (), True),), 2)
        with patch.object(qualification, "boards", return_value=[("small", board)]):
            audit = qualification.qualify("train", [41])
        self.assertEqual(audit["boards"], 1)
        self.assertEqual(audit["decisions"], 3 * audit["histories"])
        self.assertGreaterEqual(audit["concrete_transitions"], 24)
        self.assertTrue(audit["adverse"]["mixed_support_rejected"])

    def test_checker_catches_unselected_action(self):
        board = Board((Node("k", 1, (), True),), 2)
        actual_step = qualification.transition

        def broken(rules, board, goal, state, action, bit):
            answer = actual_step(rules, board, goal, state, action, bit)
            if action == "abstain":  # an optimal policy never needs to model its feedback
                return answer[0], "invalid report", answer[2], answer[3]
            return answer

        with patch.object(qualification, "boards", return_value=[("small", board)]):
            with patch.object(qualification, "transition", side_effect=broken):
                with self.assertRaisesRegex(AssertionError, "transition disagreement.*abstain"):
                    qualification.qualify("train", [41])


if __name__ == "__main__":
    unittest.main()
