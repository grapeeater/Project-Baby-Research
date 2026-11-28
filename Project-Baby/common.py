"""Public interface shared by all learners. No simulator imports or private fields."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Node:
    badge: str
    price: int
    edges: tuple[int, ...]
    terminal: bool = False


@dataclass(frozen=True)
class Board:
    nodes: tuple[Node, ...]
    horizon: int


@dataclass(frozen=True)
class State:
    node: int = 0
    remaining: int = 0
    mark: str = '?'
    used: bool = False


def legal(board: Board, state: State) -> tuple[str, ...]:
    if state.remaining <= 0:
        return ()
    node = board.nodes[state.node]
    choices = [] if state.used else ['read']
    choices.extend(f'go{i}' for i in range(len(node.edges)))
    if node.terminal:
        choices.extend(('out0', 'out1'))
    return (*choices, 'abstain')


def advance(board: Board, state: State, action: str, emitted=None) -> State:
    remaining = state.remaining - 1
    if action == 'read':
        mark = emitted if emitted in ('0', '1') else state.mark
        return State(state.node, remaining, mark, True)
    if action.startswith('go'):
        target = board.nodes[state.node].edges[int(action[2:])]
        return State(target, remaining, state.mark, False)
    return State(state.node, remaining, state.mark, state.used)
