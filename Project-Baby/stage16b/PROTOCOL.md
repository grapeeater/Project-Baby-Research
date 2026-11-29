# Stage XVI protocol, second attempt

Approved by the owner on 2026-11-29. Registered after the first attempt's results and **before any
world for this attempt exists**. The first attempt stands as recorded in `stage16/`.

## Why the setup is corrected

The first attempt was inconclusive: none of its eight worlds could be judged (`stage16/REPORT.md`).
The targets are defined for worlds the learner can express, and the brief did not secure that. It
asked for unusual relations (the implementation session's wording), and checked expressibility only
after the run. Under the test below, all eight fail: seven on prerequisites and `h6` on choices.

## What changes, and what does not

| Changes | Unchanged |
|---|---|
| Authors are told the shape of rule the learner can express, and asked for ordinary rules | The learner (`stage16/learner.py` and everything under it, frozen at `2229fba`) |
| Eligibility is decided before any run, and covers **choice rules** as well as prerequisites | The measures, their code and thresholds (`stage16/measure.py`) |
| Authors can check their own files for eligibility | Novelty threshold (90% overlap is a repeat), at least 3 judged worlds, arms, 24 seeds |
| New seeds 96001-96024 | One run |

## Eligibility, decided from the rules alone

1. Passes `env.check_family` on every seed.
2. Prerequisite relation expressible by the learner's explanations on every seed.
3. Correct choice, for every seed, both laws and both dial steps, expressible by one of the
   learner's compact forms (`eligibility.py`). A table over all three values does not count.
4. New against all 382 used rule sets, including the first attempt's worlds, and against earlier
   worlds of this attempt.

No learner is run to decide eligibility. All eligible worlds are judged; none is added or dropped
after any run. If fewer than 3 are eligible, further authors write more from the same brief before
any run.

Feasibility of criteria 2 and 3 on used worlds: every world the learner has handled well passes
both. `g2`, which was in the first attempt's practice set and was its slowest to adapt (24 affected
episodes to reach 90%), fails criterion 3. So criterion 3 makes eligibility stricter than "reachable"
as used before, and may favour the learner against worlds like `g2`.

## Worlds

Eight, `k1`-`k8`, by four separate agents from `AUTHOR_BRIEF.md`. The implementation session does not
read them before the run. Neither the learner nor any measure sees a world's rules except through
actions.

## Check

Arms `child`, `previous` (Stage XVb), `new`; conditions `change` and `alternate`; run once. Rows A0
to A6 exactly as in `stage16/PROTOCOL.md`. Ineligible worlds are run and reported, not judged.

**If every row passes**, Stage XVI is verified and work proceeds to Stage XVII. If a row fails it is
reported as failed.

## What a pass would and would not show

It would show that adaptation holds on rules the learner has not seen **but whose shape it was built
for**, written by authors who were told that shape. It says nothing about richer rules, which are
left to later development.

No promotion follows from this stage.
