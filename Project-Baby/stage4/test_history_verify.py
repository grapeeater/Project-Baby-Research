from itertools import product
import unittest

from .history_verify import final_bit, minimum_length, outside_pair_exists
from .history_world import Board, HistoryWorld, oracle_word


class HiddenBoardReferenceTests(unittest.TestCase):
    def test_real_controller_input_surface(self):
        from .history_verify import check_controller_interface
        self.assertIn("accounting",check_controller_interface())

    def test_private_distance_and_minimality_against_exhaustive_short_words(self):
        a=Board(0,((1,0,0),(0,1,0)),(0,1))
        b=Board(1,((1,0,0),(0,1,1)),(1,0))
        for limit in (0,1,2,3,4):
            for desired in product((0,1),repeat=2):
                words=(word for n in range(limit+1) for word in product(range(3),repeat=n))
                accepted=next((word for word in words if tuple(board.read(word) for board in (a,b))==desired),None)
                expected=None if accepted is None else len(accepted)
                self.assertEqual(minimum_length((a,b),desired,limit),expected)
                witness=oracle_word((a,b),desired,limit)
                self.assertEqual(len(witness) if witness is not None else None,expected)

    def test_out_of_menu_alias_coverage_detects_irrecoverable_transient_pair(self):
        # The alias involving start and its successor vanishes when either presses again twice.
        transient=Board(0,((1,1,1),(2,2,2),(2,2,2)),(0,0,1))
        self.assertFalse(outside_pair_exists(transient,0,1,5))
        recurring=Board(0,((0,1,0),(2,1,2),(0,2,1)),(0,0,1))
        self.assertTrue(outside_pair_exists(recurring,0,1,5))

    def test_predeclared_heldout_words_use_only_new_lengths_and_reproduce_bits(self):
        world=HistoryWorld(149,"ternary")
        seen=[set() for _ in world.boards]
        for i in range(60):
            for j,(word,board) in enumerate(zip(world.prediction_words(i),world.boards,strict=True)):
                self.assertLessEqual(5,len(word))
                self.assertLessEqual(len(word),12)
                self.assertNotIn(word,seen[j])
                seen[j].add(word)
                self.assertEqual(final_bit(board,word),board.read(word))
        for i in range(8):
            keys,targets,limit=world.challenge(i)
            boards=tuple(world.boards[k] for k in keys)
            self.assertEqual(minimum_length(boards,targets,limit),world.challenge_info(i)["min_length"])


if __name__=="__main__":
    unittest.main()
