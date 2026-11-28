"""Fresh seeded boards; previously exposed ternary laws are held out."""
import json
from functools import lru_cache
from pathlib import Path
from stage4.history_world import BOARDS, HistoryWorld as OriginalWorld, _board
from stage5.world import law_key
from stage6.world import HistoryWorld as PastWorld, excluded_ternary, P as PREVIOUS

P = json.loads(Path(__file__).with_name("protocol.json").read_text(encoding="utf8"))

@lru_cache(maxsize=1)
def exclusions():
    old=set(excluded_ternary())
    old.update(law_key(b) for seed in PREVIOUS["official"] for b in PastWorld(seed,"ternary").boards)
    old.update(law_key(_board(seed,"ternary",i)[0]) for seed in P["dev"] for i in range(BOARDS))
    return frozenset(old)

class HistoryWorld(OriginalWorld):
    def __init__(self,seed,family):
        if seed not in P["dev"]+P["official"]:
            raise ValueError("Unregistered seed")
        unavailable=set(exclusions()) if family=="ternary" and seed in P["official"] else set()
        selected=[]
        for i in range(BOARDS):
            for attempt in range(1000):
                salt=seed if attempt==0 else (seed,"stage7-redraw",i,attempt)
                b,_=_board(salt,family,i)
                key=law_key(b)
                if key not in unavailable:
                    unavailable.add(key)
                    selected.append((b,attempt+1))
                    break
            else:
                raise ValueError("Board sampling exhausted")
        self.seed=seed
        self.boards=tuple(b for b,_ in selected)
        self.law_sampling_attempts=tuple(n for _,n in selected)
        self._catalog={}
        self._pool={}
        self._eligibility={}
        self._prepare_goals()
