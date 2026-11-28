"""Evaluator-side parcel simulator, raw stream adapter and bounded task families.

Only Board, goal and State cross the agent interface. A scanner badge is a
visible hardware type. Neither its support nor the active rulebook is provided.
"""
from dataclasses import dataclass
from datetime import date
from random import Random
from collections import deque
import weakref

from common import Board, Node, State, advance, legal


class Rules:
    badges = ("k", "l", "m")
    goals = ("A", "B", "C")

    def __init__(self, seed: int):
        self.seed = seed
        rng = Random(f"baby-world-laws/{seed}")
        self.reader_order = tuple(rng.sample(self.badges, 3))
        self.modes = dict(zip(self.goals, rng.sample(["any", "direct", "inverse"], 3)))
        self.live_readers = frozenset(self.reader_order[:1])

    def shifted(self):
        result = Rules(self.seed)
        result.live_readers = self.live_readers | {self.reader_order[1]}
        return result

    def signal(self, badge: str, bit: int) -> str:
        return str(bit) if badge in self.live_readers else "-"

    def accepts(self, goal: str, bit: int, action: str) -> bool:
        mode = self.modes[goal]
        return mode == "any" or int(action[-1]) == bit ^ (mode == "inverse")


@dataclass(frozen=True)
class Stream:
    """Input consists of metadata chunks, a numeric pair and a closing chunk.

    go0 consumes a chunk; go1 also copies its metadata into one bounded slot.
    At close the slot, if occupied, supplies the metadata in place of the
    closing field. A READ decodes one field; retaining its raw bytes is separate.
    """
    tags: tuple[str, ...]
    prices: tuple[int, ...]
    numbers: tuple[int, int]
    states: tuple[tuple[int, int | None], ...]
    prefixes: tuple[tuple[int, ...], ...]

    def packet(self, rules, bit):
        fields = tuple(f"{tag}={rules.signal(tag, bit)}".encode("ascii") for tag in self.tags)
        left, right = self.numbers
        return fields, f"{left:02}/{right:02}".encode("ascii")

    def open(self, rules, bit, site=0):
        fields, payload = self.packet(rules, bit)
        reader = StreamCursor(fields, payload)
        # The finite checker forks public states. Reconstruct its native cursor
        # by executing a real prefix. Live episodes open once, at the beginning.
        for choice in self.prefixes[site]:
            reader.consume(copy=bool(choice))
        return reader

    @staticmethod
    def emit(payload, swap):
        left, right = (int(x) for x in payload.split(b"/"))
        month, day = (right, left) if swap else (left, right)
        return date(2001, month, day).isoformat()

    def grade(self, payload, rules, goal, bit, action):
        mode = rules.modes[goal]
        result = self.emit(payload, action == "out1")
        valid = (self.emit(payload, False), self.emit(payload, True))
        if mode == "any":
            return result in valid
        required = bit if mode == "direct" else 1 - bit
        return result == valid[required]


class StreamCursor:
    """Non-seekable input. Consumed chunks leave the queue on every advance."""
    def __init__(self, fields, payload):
        self.pending = deque(fields)
        self.payload = payload
        self.slot = None
        self.offset = 0

    def consume(self, copy):
        if len(self.pending) <= 1:
            raise ValueError("Cannot advance past the closing chunk")
        expired = self.pending.popleft()
        if copy:
            self.slot = bytes(memoryview(expired))
        self.offset += 1

    def read(self):
        if len(self.pending) == 1 and self.slot is not None:
            field = self.slot
        else:
            field = self.pending[0]
        return field.split(b"=", 1)[1].decode("ascii")


# The evaluator maps the public graph instance back to its raw packet grammar.
# The mapping holds no reference to the Board and expires when a run drops it.
_streams = {}


def stream_program(board):
    entry = _streams.get(id(board))
    return entry[1] if entry is not None and entry[0]() is board else None


def stream_workspace(board, state):
    program = stream_program(board)
    if program is None or program.states[state.node][1] is None:
        return 0
    return 3  # ASCII tag, '=', encoded value (including '-' for blank).


def _stream_board(tags, prices, numbers, horizon):
    states = [(0, None)]
    prefixes = [()]
    nodes = []
    for site, (cursor, retained) in enumerate(states):
        closing = cursor == len(tags) - 1
        source = retained if closing and retained is not None else cursor
        destinations = []
        if not closing:
            for choice, new_slot in enumerate((retained, cursor)):
                target = (cursor + 1, new_slot)
                if target not in states:
                    states.append(target)
                    prefixes.append(prefixes[site] + (choice,))
                destinations.append(states.index(target))
        nodes.append(Node(tags[source], prices[cursor], tuple(destinations), closing))
    board = Board(tuple(nodes), horizon)
    program = Stream(tuple(tags), tuple(prices), tuple(numbers), tuple(states), tuple(prefixes))
    key = id(board)
    _streams[key] = (weakref.ref(board, lambda _, k=key: _streams.pop(k, None)), program)
    return board


def _line(tags, prices, horizon):
    return Board(tuple(Node(tag, price, (i+1,) if i+1 < len(tags) else (),
                            i+1 == len(tags))
                       for i, (tag, price) in enumerate(zip(tags, prices))), horizon)


def _fork(tags, prices, edges, horizon):
    return Board(tuple(Node(tag, price, dest, not dest)
                       for tag, price, dest in zip(tags, prices, edges)), horizon)


def boards(split: str, seed: int, rules: Rules) -> list[tuple[str, Board]]:
    """Each seed instantiates the same named family templates with varied prices.

    World generation can stratify hidden laws. The learner receives the public
    graph and opaque goal only. Descriptive template IDs go to the logger.
    """
    rng = Random(f"baby-geometry/{split}/{seed}")
    r, changed, blank = rules.reader_order
    cheap = rng.choice((1, 2))
    dear = rng.choice((3, 4, 5))
    if split == "train":
        return [
            ("entrance", _line((r, changed), (dear, cheap), 3)),
            ("late", _line((blank, r), (cheap, cheap), 4)),
            ("both", _line((r, r), (dear, cheap), 4)),
            ("silent", _line((changed, blank), (dear, cheap), 4)),
            ("middle", _line((changed, r, blank), (cheap, cheap, dear), 5)),
            ("arrival", _line((blank, changed, r), (cheap, dear, cheap), 5)),
        ]
    if split == "parcel":
        fork = ((1, 2), (3,), (3,), ())
        arms = ((1, 2), (), ())
        return [
            ("parcel/left", _fork((blank,r,changed,blank), (cheap,cheap,dear,cheap), fork, 5)),
            ("parcel/right", _fork((changed,blank,r,blank), (cheap,dear,cheap,cheap), fork, 4)),
            ("parcel/bypass", _fork((r,changed,r), (dear,cheap,cheap), arms, 3)),
            ("parcel/tight", _fork((r,changed,blank), (dear,cheap,cheap), arms, 2)),
            ("parcel/silent", _fork((blank,changed,blank,changed), (cheap,dear,cheap,cheap), fork, 5)),
            ("parcel/deadline", _fork((r,blank,r,changed), (dear,cheap,cheap,cheap), fork, 2)),
        ]
    if split == "parser":
        choices = [
            ("carry", (r,changed,blank), (dear,dear,cheap), 4),
            ("header", (blank,r,changed,blank), (dear,dear,cheap,cheap), 5),
            ("trailer", (changed,blank,r), (cheap,dear,cheap), 5),
            ("overwrite", (r,blank,changed,r), (dear,cheap,dear,cheap), 5),
            ("absent", (blank,changed,blank), (cheap,dear,cheap), 5),
            ("tight", (r,blank,r), (cheap,dear,cheap), 3),
        ]
        return [(f"stream/{name}", _stream_board(tags, prices, rng.sample(range(1,13),2), horizon))
                for name, tags, prices, horizon in choices]
    if split == "drift":
        return [
            ("drift/new-early", _line((changed,blank), (cheap,dear), 4)),
            ("drift/new-late", _line((blank,changed), (dear,cheap), 4)),
            ("drift/cheaper", _line((r,changed), (dear,cheap), 4)),
            ("drift/unchanged", _line((blank,r), (dear,cheap), 4)),
            ("drift/blank", _line((blank,blank), (cheap,dear), 4)),
            ("drift/middle", _line((blank,changed,blank), (cheap,cheap,dear), 5)),
        ]
    raise ValueError(f"Unknown split {split!r}")


def transition(rules: Rules, board: Board, goal: str, state: State, action: str, bit: int):
    stream = stream_program(board)
    reader = stream.open(rules, bit, state.node) if stream else None
    return _step(rules, board, goal, state, action, bit, stream, reader)


def episode_stepper(rules, board, goal, bit):
    """Return a single-episode function. Streaming trials physically consume bytes."""
    stream = stream_program(board)
    reader = stream.open(rules, bit) if stream else None
    expected = State(remaining=board.horizon)
    finished = False

    def step(state, action):
        nonlocal expected, finished
        if finished or state != expected:
            raise ValueError("Episode already finished or state is out of sequence")
        result = _step(rules, board, goal, state, action, bit, stream, reader)
        expected, _, finished, _ = result
        return result
    return step


def _step(rules, board, goal, state, action, bit, stream, reader):
    if bit not in (0, 1) or goal not in rules.goals:
        raise ValueError("Invalid hidden mode or task")
    if action not in legal(board, state):
        raise ValueError(f"Illegal action {action!r} at {state}")
    node = board.nodes[state.node]
    emitted = None
    if action == "read":
        if stream is None:
            emitted = rules.signal(node.badge, bit)
        else:
            emitted = reader.read()
    if reader is not None and action.startswith("go"):
        reader.consume(copy=action == "go1")
    after = advance(board, state, action, emitted)
    if action == "abstain":
        return after, emitted, True, None
    if action.startswith("out"):
        if stream is None:
            success = rules.accepts(goal, bit, action)
        else:
            success = stream.grade(reader.payload, rules, goal, bit, action)
        return after, emitted, True, success
    if after.remaining == 0:
        return after, emitted, True, False
    return after, emitted, False, None
