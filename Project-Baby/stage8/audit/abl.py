import sys, json
sys.path.insert(0, r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby")
import numpy as np
from stage4.history_world import _board
from stage4.history_learner import HistoryLearner
from stage5.learner import Learner
from oos import run, MENU

class NoStop(Learner):
    """Stage V with the 99% modeled-confidence stop removed (stop only when one rule is left)."""
    def choose_query(self, menu, remaining):
        self.verify()
        if len(self.alive) == 1:
            return None
        cands = sorted((tuple(w) for w in menu if len(w)+1 <= remaining and tuple(w) not in self.obs), key=lambda w: (len(w), w))
        weights = self._weights(); total = float(weights.sum()); best = None
        for w in cands:
            bits = self._bits(w)
            if not bits.any() or bits.all(): continue
            p = float(weights[bits.astype(bool)].sum())/total
            v = 2*p*(1-p)/(len(w)+1)
            if best is None or v > best[0]+1e-12: best = (v, w)
        return best[1] if best else None

for fam, lo, hi in (("ternary", 700000, 700200), ("binary", 700000, 700100)):
    rows = []
    for seed in range(lo, hi):
        for i in range(3):
            board, _ = _board(seed, fam, i)
            rows.append((*run(Learner("consistent"), board), *run(NoStop("consistent"), board), *run(HistoryLearner("version"), board)))
    a = np.array(rows); ok = a[:, 1] == 0
    print(json.dumps(dict(family=fam, boards=len(a),
        stage5_cost=a[:,0].mean(), nostop_cost=a[:,3].mean(), control_cost=a[:,6].mean(),
        nostop_errors=int((a[:,4]>0).sum()),
        stage5_failed_boards=int((~ok).sum()),
        stage5_cost_on_clean=a[ok,0].mean(), control_cost_on_clean=a[ok,6].mean(),
        stage5_cost_on_failed=a[~ok,0].mean() if (~ok).any() else None,
        control_cost_on_failed=a[~ok,6].mean() if (~ok).any() else None), indent=1, default=float))
