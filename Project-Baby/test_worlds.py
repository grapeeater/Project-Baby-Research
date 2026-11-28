import itertools
import unittest
from dataclasses import fields

from common import Board, Node, State, legal
from reference import shared_outputs, solve
from worlds import Rules, boards, episode_stepper, stream_program, stream_workspace, transition


class FiniteWorldTests(unittest.TestCase):
    def setUp(self):
        self.rules = Rules(41)  # declared development seed
        self.live, self.changed, self.blank = self.rules.reader_order
        self.goal = next(g for g in self.rules.goals if self.rules.modes[g] == "direct")
        self.any_goal = next(g for g in self.rules.goals if self.rules.modes[g] == "any")

    def test_expiring_read_requires_full_contingent_tail(self):
        board = Board((Node(self.live, 4, (1,)), Node(self.blank, 1, (), True)), 3)
        start = State(remaining=3)
        self.assertEqual((True, 4, ("read",)), solve(self.rules, board, self.goal, start))
        self.assertEqual((True, 0, ("go0",)), solve(self.rules, board, self.any_goal, start))
        after, report, done, _ = transition(self.rules, board, self.goal, start, "go0", 1)
        self.assertEqual((None, False), (report, done))
        self.assertFalse(solve(self.rules, board, self.goal, after)[0])
        for bit in (0, 1):
            read, value, *_ = transition(self.rules, board, self.goal, start, "read", bit)
            self.assertEqual(str(bit), value)
            end, *_ = transition(self.rules, board, self.goal, read, "go0", bit)
            _, _, done, accepted = transition(self.rules, board, self.goal, end, f"out{bit}", bit)
            self.assertEqual((True, True), (done, accepted))

    def test_postponement_and_deadline(self):
        board = Board((Node(self.live, 4, (1,)), Node(self.live, 1, (), True)), 3)
        self.assertEqual((True, 1, ("go0",)), solve(self.rules, board, self.goal, State(remaining=3)))
        self.assertFalse(solve(self.rules, board, self.goal, State(remaining=2))[0])
        result = transition(self.rules, board, self.any_goal, State(remaining=1), "go0", 0)
        self.assertEqual((True, False), result[2:])
        abstained = transition(self.rules, board, self.goal, State(remaining=1), "abstain", 0)
        self.assertEqual((True, None), abstained[2:])

    def test_ties_and_pairwise_trap(self):
        pairs = ({"x", "y"}, {"y", "z"}, {"z", "x"})
        for a, b in itertools.combinations(pairs, 2):
            self.assertTrue(a & b)
        self.assertEqual(frozenset(), shared_outputs(pairs))
        board = Board((Node(self.blank, 2, (), True),), 1)
        self.assertEqual((True, 0, ("out0", "out1")),
                         solve(self.rules, board, self.any_goal, State(remaining=1)))

    def test_public_interface_and_drift_scope(self):
        self.assertEqual(["nodes", "horizon"], [f.name for f in fields(Board)])
        self.assertEqual(["node", "remaining", "mark", "used"], [f.name for f in fields(State)])
        board = boards("train", 41, self.rules)[0][1]
        start = State(remaining=board.horizon)
        moves = [transition(self.rules, board, self.goal, start, "go0", b) for b in (0, 1)]
        self.assertEqual(moves[0], moves[1])
        changed = self.rules.shifted()
        self.assertEqual({self.changed}, changed.live_readers ^ self.rules.live_readers)
        self.assertEqual(self.rules.modes, changed.modes)
        for b in (0, 1):
            self.assertEqual("-", self.rules.signal(self.changed, b))
            self.assertEqual(str(b), changed.signal(self.changed, b))

    def test_physical_copy_and_discard(self):
        board = dict(boards("parser", 41, self.rules))["stream/carry"]
        spec = stream_program(board)
        source = spec.open(self.rules, 1)
        unique_header = source.pending[0]
        source.consume(copy=True)
        self.assertNotIn(unique_header, source.pending)
        self.assertEqual(unique_header, source.slot)
        self.assertIsNot(unique_header, source.slot)
        source.consume(copy=False)
        self.assertEqual("1", source.read())
        discarded = spec.open(self.rules, 1)
        discarded.consume(copy=False)
        discarded.consume(copy=False)
        self.assertIsNone(discarded.slot)
        self.assertEqual("-", discarded.read())
        overwritten = spec.open(self.rules, 1)
        overwritten.consume(copy=True)
        overwritten.consume(copy=True)
        self.assertNotEqual(unique_header, overwritten.slot)
        self.assertEqual("-", overwritten.read())

        start = State(remaining=board.horizon)
        self.assertEqual((True, board.nodes[-1].price, ("go1",)), solve(self.rules, board, self.goal, start))
        for bit in (0, 1):
            step = episode_stepper(self.rules, board, self.goal, bit)
            now = start
            for action in ("go1", "go0"):
                now, _, done, _ = step(now, action)
                self.assertFalse(done)
                self.assertEqual(3, stream_workspace(board, now))
            now, symbol, _, _ = step(now, "read")
            self.assertEqual(str(bit), symbol)
            self.assertTrue(step(now, f"out{bit}")[3])
            with self.assertRaises(ValueError):
                step(now, "out0")

    def test_stream_outputs_are_materialized_dates(self):
        board = boards("parser", 41, self.rules)[0][1]
        spec = stream_program(board)
        for bit in (0, 1):
            raw, payload = spec.packet(self.rules, bit)
            first, second = (int(s) for s in payload.decode("ascii").split("/"))
            expected = [f"2001-{first:02}-{second:02}", f"2001-{second:02}-{first:02}"]
            self.assertNotEqual(*expected)
            self.assertEqual(3, len(raw[0]))
            for action in (0, 1):
                self.assertEqual(expected[action], spec.emit(payload, action))
                for goal, mode in self.rules.modes.items():
                    want = mode == "any" or expected[action] == expected[bit if mode=="direct" else 1-bit]
                    self.assertEqual(want, spec.grade(payload, self.rules, goal, bit, f"out{action}"))

    def test_all_native_paths_match_compiled_stream(self):
        for _, board in boards("parser", 41, self.rules):
            program = stream_program(board)
            for bit in (0, 1):
                for actions in itertools.product((0, 1), repeat=len(program.tags)-1):
                    reader = program.open(self.rules, bit)
                    site = 0
                    for choice in (*actions, None):
                        badge = board.nodes[site].badge
                        self.assertEqual(self.rules.signal(badge, bit), reader.read())
                        restored = program.open(self.rules, bit, site)
                        self.assertEqual((reader.pending, reader.slot), (restored.pending, restored.slot))
                        if choice is not None:
                            site = board.nodes[site].edges[choice]
                            reader.consume(copy=bool(choice))

    def test_blank_read_preserves_evidence(self):
        board = Board((Node(self.blank, 1, (), True),), 2)
        before = State(0, 2, "0", False)
        after, signal, *_ = transition(self.rules, board, self.goal, before, "read", 0)
        self.assertEqual(("-", "0", True), (signal, after.mark, after.used))
        self.assertNotIn("read", legal(board, after))


if __name__ == "__main__":
    unittest.main()
