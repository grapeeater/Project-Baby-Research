"""Audit step 4: (a) end-to-end mutation of the learner to see whether the T6 checker can fire;
(b) reproducibility of the stored peak_bytes figure. Writes stage10/audit/a4_more.json only.
Run from Project-Baby:  py -3.12 -B stage10/audit/a4_more.py
"""
import gzip, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent))
from audit_common import ARMS, CONDITIONS, FAMILIES, FINAL, RESULTS
from stage10.learner import Knowledge
from stage10.study import run_lifetime

out = {}
# (b) single process, one after another
diff = []
for key in [(f, c, L, a) for f in FAMILIES for c in CONDITIONS for L in FINAL for a in ARMS]:
    with gzip.open(RESULTS / ("%s-%s-%d-%s.json.gz" % key), "rt") as h:
        stored = json.load(h)["peak_bytes"]
    again = run_lifetime(key)[1]["peak_bytes"]
    if again != stored:
        diff.append([*key, stored, again])
out["peak_bytes_not_reproduced_single_process"] = diff
print(len(diff), diff[:10])

# (a) a learner that ignores a failed prediction and overwrites the rule, keeping old evidence
adv0, fail0 = Knowledge.advanced, Knowledge.failed
def advanced(self, step, marking, choice, met, episode):
    mask = self.choice.get((step, marking), 15)
    if not mask >> choice & 1:
        self.choice[step, marking] = 1 << choice
        self.proof.setdefault((step, marking), []).append((choice, True, episode))
        return
    return adv0(self, step, marking, choice, met, episode)
def failed(self, step, marking, choice, met, episode):
    if self.choice.get((step, marking), 15) == 1 << choice:
        return True          # shrug: keep the rule, record nothing
    return fail0(self, step, marking, choice, met, episode)
Knowledge.advanced, Knowledge.failed = advanced, failed
try:
    v = {f"{f}/{c}/{L}": run_lifetime((f, c, L, "baby"))[1]["violations"]
         for f in FAMILIES for c in ("stable", "sudden") for L in (20001, 20002, 20003)}
finally:
    Knowledge.advanced, Knowledge.failed = adv0, fail0
out["mutant_overwrites_rule_keeps_old_evidence"] = v
print(v)
# a learner that merely ignores contradicting failures (records nothing, keeps the rule)
Knowledge.failed = failed
try:
    v = {}
    for f in FAMILIES:
        for L in (20001, 20002, 20003):
            run = run_lifetime((f, "sudden", L, "baby"))[1]
            v[f"{f}/sudden/{L}"] = dict(violations=run["violations"],
                                        success_50_59=sum(r["success"] for r in run["episodes"][50:60]))
finally:
    Knowledge.failed = fail0
out["mutant_ignores_failed_predictions"] = v
print(v)
(HERE / "a4_more.json").write_text(json.dumps(out, indent=1) + "\n")
