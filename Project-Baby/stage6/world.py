"""Fresh seeded boards with held-out three-state mechanisms."""
import json
from functools import lru_cache
from pathlib import Path
from stage4.history_world import BOARDS, HistoryWorld as OriginalWorld, _board
from stage5.world import HistoryWorld as PriorWorld, PROTOCOL as PRIOR, law_key

P = json.loads(Path(__file__).with_name("protocol.json").read_text(encoding="utf8"))

@lru_cache(maxsize=1)
def excluded_ternary():
    keys = {law_key(_board(s,"ternary",i)[0]) for s in PRIOR["prior_history_seeds"]+PRIOR["dev"]+P["dev"] for i in range(BOARDS)}
    keys.update(law_key(b) for s in PRIOR["official"] for b in PriorWorld(s,"ternary").boards)
    return frozenset(keys)

class HistoryWorld(OriginalWorld):
    def __init__(self, seed, family):
        if seed not in P["dev"]+P["official"]:
            raise ValueError("Unregistered seed")
        selected=[]
        unavailable=set(excluded_ternary()) if family=="ternary" and seed in P["official"] else set()
        for i in range(BOARDS):
            for attempt in range(1000):
                salt=seed if not attempt else (seed,"stage6-redraw",i,attempt)
                board,_=_board(salt,family,i)
                key=law_key(board)
                if key not in unavailable:
                    selected.append((board,attempt+1))
                    unavailable.add(key)
                    break
            else:
                raise ValueError("No distinct board")
        self.seed=seed
        self.boards=tuple(b for b,_ in selected)
        self.law_sampling_attempts=tuple(n for _,n in selected)
        self._catalog={}
        self._pool={}
        self._eligibility={}
        self._prepare_goals()
