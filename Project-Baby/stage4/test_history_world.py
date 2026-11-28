from collections import Counter
from itertools import combinations, product
import unittest

from .history_world import Board, HistoryWorld, JOINT_LIMIT, oracle_word, training_words


def words(limit):
    for n in range(limit+1):
        yield from product(range(3),repeat=n)


def end_state(board, start, word):
    state=start
    for a in word:
        state=board.transitions[state][a]
    return state


class HistoryWorldTests(unittest.TestCase):
    def test_reachability_and_pairwise_distinguishing_suffix(self):
        for family in ("binary","ternary"):
            for seed in (-1031,-1032,-1033,-1034):
                world=HistoryWorld(seed,family)
                for board in world.boards:
                    size=len(board.transitions)
                    self.assertEqual(size,2 if family=="binary" else 3)
                    all_states=set(range(size))
                    self.assertEqual({end_state(board,board.start,w) for w in words(size-1)},all_states)
                    for a,b in combinations(all_states,2):
                        self.assertTrue(any(board.lights[end_state(board,a,w)]!=board.lights[end_state(board,b,w)]
                                            for w in words(size)))
                    for w in words(4):
                        self.assertEqual(board.read(w),board.lights[end_state(board,board.start,w)])

    def test_query_reset_and_terminal_observations(self):
        # Toggle, reset, identity. Observation type carries only the end light.
        board=Board(0,((1,0,0),(0,0,1)),(1,0))
        self.assertEqual([board.read(w) for w in ((),(0,),(0,0),(1,),(0,))],[1,0,1,1,0])
        with self.assertRaises(ValueError):
            board.read((0,3))
        self.assertEqual(len(training_words(4)),121)
        self.assertIn((),training_words(4))

    def test_test_words_private_law_independent_and_train_disjoint(self):
        seed=-1035
        a,b=HistoryWorld(seed,"binary"),HistoryWorld(seed,"ternary")
        buckets=[set() for _ in range(3)]
        for i in range(64):
            self.assertEqual(a.prediction_words(i),b.prediction_words(i))
            for store,w in zip(buckets,a.prediction_words(i)):
                self.assertTrue(5<=len(w)<=12)
                self.assertNotIn(w,store)
                store.add(w)
        self.assertTrue(all({len(x) for x in store}==set(range(5,13)) for store in buckets))
        self.assertEqual(a.boards,HistoryWorld(seed,"binary").boards)
        self.assertNotEqual(a.boards,HistoryWorld(seed-1,"binary").boards)

    def test_product_solver_goal_selection_and_chance_by_word_enumeration(self):
        for family in ("binary","ternary"):
            world=HistoryWorld(-1036,family)
            for i in range(2):
                ids,targets,limit=world.challenge(i)
                self.assertEqual(len(ids),2+i)
                boards=tuple(world.boards[j] for j in ids)
                info=world.challenge_info(i)
                counts=Counter()
                minimum={}
                for w in words(limit):
                    output=tuple(board.read(w) for board in boards)
                    counts[output]+=1
                    minimum.setdefault(output,len(w))
                answer=oracle_word(boards,targets,limit)
                self.assertIsNotNone(answer)
                self.assertEqual(tuple(b.read(answer) for b in boards),targets)
                self.assertEqual(len(answer),info["min_length"])
                self.assertEqual(minimum[targets],len(answer))
                self.assertEqual(counts.total(),sum(3**length for length in range(JOINT_LIMIT+1)))
                self.assertAlmostEqual(counts[targets]/counts.total(),info["random_success"])
                drops=[]
                for k in range(len(ids)):
                    drops.append(min(length for out,length in minimum.items()
                                     if out[:k]+out[k+1:]==targets[:k]+targets[k+1:]))
                self.assertEqual(tuple(drops),info["drop_lengths"])
                self.assertEqual(all(x<len(answer) for x in drops),info["strict_joint"])
                self.assertEqual(info["used_fallback"],info["strict_joint_count"]==0)

    def test_phase_and_seed_never_in_query_return(self):
        a=Board(0,((1,0,0),(0,0,1)),(1,0))
        b=Board(0,((1,0,1),(0,0,1)),(1,0))
        for w in ((),(0,),(1,),(1,0),(0,1,0)):
            self.assertIs(type(a.read(w)),int)
            self.assertEqual(a.read(w),b.read(w))
        self.assertNotEqual(a.read((2,)),b.read((2,)))
