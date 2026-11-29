import sys, gzip, json
from pathlib import Path
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P)); sys.path.insert(0, str(Path(__file__).parent))
import a14_rerun as A
from a14_rerun import Spy, drive, needed, beliefs
from stage12 import study as xii
from stage12.learner import pair_id, TUPLES
from stage14.study import family
n, l = sys.argv[1], int(sys.argv[2])
rules = family(n, l); Spy.rules = rules
lr = Spy("baby"); lr.count = {}
prev = {}
for idx in range(150):
    sc = xii.training_scene(rules, n, l, idx)
    T = sc.targets; need = needed(rules, T, sc.goals)
    # before the episode: unproven pairs she believes (>0.5) that are false, with target needed
    fb = [(i, j, round(lr.relations.probability(T[i], T[j]), 3)) for i in range(len(T)) for j in range(len(T)) if i != j
          and lr.relations.probability(T[i], T[j]) > 0.5 and not rules.requires(T[i], T[j])]
    lr.start(sc)
    scores = {i: [round(max(lr.contexts[lr.current].scores(s, T[i])), 2) for s in (0, 1)] for i, _, _ in fb}
    log, _ = drive(lr, rules, sc, False, 80, False)
    cnt = {k: v - prev.get(k, 0) for k, v in lr.count.items() if v - prev.get(k, 0)}; prev = dict(lr.count)
    if fb or any(k.endswith("false") for k in cnt):
        print(idx, "tier", lr.relations.tier(), "false-believed in scene", fb, "needed", sorted(need), "goals", sc.goals, "choice scores", scores, "events", cnt, "log", log)
print("totals", lr.count, "beliefs fp/miss", beliefs(rules, lr.relations))
