import sys
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
sys.path.insert(0, str(Path(__file__).parent))
from stage12 import study as xii
from stage12.learner import TUPLES, pair_id, Learner as Previous
from stage13.learner import Learner
from stage13.study import family
from a13_rerun import drive, needed
for l in (80010, 80012):
    rules = family("alpha", l); q = rules.q
    def fp(t, u):   # over-general belief: the two non-q attributes total one lower, q differs
        return t != u and (sum(t) - t[q]) - (sum(u) - u[q]) == 1 and t[q] != u[q]
    lr = Learner("baby"); rows = []
    for idx in range(150):
        sc = xii.training_scene(rules, "alpha", l, idx); T = sc.targets
        need = needed(rules, T, sc.goals)
        inst = [(i, j) for i in need for j in range(len(T)) if j not in need and fp(T[i], T[j])]
        lr.start(sc)
        pb = [round(lr.relations.probability(T[i], T[j]), 3) for i, j in inst]
        log, _ = drive(lr, rules, sc, False, 80, False)
        if inst:
            dial = [0]*len(T); tested = False; order = []
            for i, c, adv in log:
                if adv:
                    if dial[i] == 0 and any(a == i and dial[b] < 2 for a, b in inst): tested = True
                    dial[i] += 1
            dis_done = [j for _, j in inst if dial[j] == 2]
            rows.append((idx, len(inst), pb, "tested" if tested else "untested", "distractor completed" if dis_done else "", len(log), 2*len(need)))
    print("alpha", l, "episodes with (needed target, distractor) believed-prerequisite pairs:", len(rows))
    for r in rows: print("  ", r)
