"""Private evaluator. Supply the same switchboard challenges with a law-disjoint final split."""
import json
from functools import lru_cache
from pathlib import Path

from stage4.history_world import BOARDS, HistoryWorld as OriginalWorld, _board

PROTOCOL = json.loads(Path(__file__).with_name("protocol.json").read_text(encoding="utf8"))


def law_key(board):
    """Canonical rooted signature for a reachable minimal deterministic Moore machine."""
    order = [board.start]
    ids = {board.start: 0}
    rows = []
    for state in order:
        targets = []
        for target in board.transitions[state]:
            if target not in ids:
                ids[target] = len(order)
                order.append(target)
            targets.append(ids[target])
        rows.append((board.lights[state], *targets))
    return tuple(rows)


@lru_cache(maxsize=2)
def excluded(family):
    seeds = PROTOCOL["prior_history_seeds"] + PROTOCOL["dev"]
    return frozenset(law_key(_board(seed, family, index)[0])
                     for seed in seeds for index in range(BOARDS))


def draw(seed, family):
    if seed in PROTOCOL["dev"]:
        return tuple(_board(seed, family, i) for i in range(BOARDS))
    if seed not in PROTOCOL["official"]:
        raise ValueError("Unregistered evaluation seed")
    unavailable = set(excluded(family))
    accepted = []
    for index in range(BOARDS):
        for attempt in range(1000):
            salt = seed if attempt == 0 else (seed, "Stage V redraw", index, attempt)
            board, _ = _board(salt, family, index)
            key = law_key(board)
            if key not in unavailable:
                unavailable.add(key)
                accepted.append((board, attempt + 1))
                break
        else:
            raise ValueError("Novel-law sampling limit reached")
    return tuple(accepted)


class HistoryWorld(OriginalWorld):
    def __init__(self, seed, family):
        self.seed = seed
        generated = draw(seed, family)
        self.boards = tuple(board for board, _ in generated)
        self.law_sampling_attempts = tuple(attempts for _, attempts in generated)
        self._catalog = {}
        self._pool = {}
        self._eligibility = {}
        self._prepare_goals()
