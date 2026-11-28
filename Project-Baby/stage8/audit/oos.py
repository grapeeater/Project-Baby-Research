"""Out-of-sample audit: Stage V learner vs exact control on fresh boards.
Read-only with respect to the project; writes nothing there."""
import sys, json, time
from itertools import product
sys.path.insert(0, r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby")
import numpy as np
from stage4.history_world import _board, training_words
from stage4.history_learner import HistoryLearner
from stage5.learner import Learner

MENU = training_words(4)
TEST = [w for n in range(5, 8) for w in product((0, 1, 2), repeat=n)]  # 3159 unseen words

def run(model, board, threshold=None):
    remaining, cost = 80, 0
    while remaining:
        w = model.choose_query(MENU, remaining)
        if w is None:
            break
        model.observe(w, board.read(w))
        remaining -= len(w) + 1
    cost = 80 - remaining
    wrong = sum(model.predict(w) != board.read(w) for w in TEST)
    surv = len(model.alive)
    return cost, wrong, surv

def main(family, seeds):
    rows = []
    for seed in seeds:
        for i in range(3):
            board, _ = _board(seed, family, i)
            b = run(Learner("consistent"), board)
            c = run(HistoryLearner("version"), board)
            rows.append((seed, i, *b, *c))
    a = np.array(rows)
    n = len(a)
    out = dict(family=family, boards=n,
        baby_cost=float(a[:, 2].mean()), control_cost=float(a[:, 5].mean()),
        saving=float(1 - a[:, 2].mean() / a[:, 5].mean()),
        baby_boards_with_errors=int((a[:, 3] > 0).sum()),
        baby_error_rate_words=float(a[:, 3].sum() / (n * len(TEST))),
        baby_unresolved_stops=int((a[:, 4] > 1).sum()),
        control_boards_with_errors=int((a[:, 6] > 0).sum()),
        control_unresolved=int((a[:, 7] > 1).sum()),
        worst_boards=[[int(x) for x in r] for r in a[a[:, 3] > 0][:12]])
    print(json.dumps(out, indent=1), flush=True)

if __name__ == "__main__":
    fam, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    t = time.time()
    main(fam, range(lo, hi))
    print("seconds", round(time.time() - t, 1))
