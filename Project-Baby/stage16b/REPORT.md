# Stage XVI results, second attempt: passed

Run once from `2b9928d` on 2026-11-29. Seven eligible new worlds (`k7` excluded before the run: its
prerequisite rule repeats another new world), 24 seeds, learner unchanged since `2229fba`.
**All rows passed.** No promotion follows. Not audited.

| Row | Requirement | Child | Stage XVb | Stage XVI | Result |
|---|---|---|---|---|---|
| A1 | affected success, first 30 episodes, at least 75% | 70.0% | 84.4% | **84.4%** | pass |
| A2 | affected episodes to reach 90%, at most 15 | 27 | 14 | **14** | pass, margin 1 |
| A3 | late affected success, at least 95% | 97.4% | 99.8% | 99.8% | pass |
| A4 | first affected episode on return, at least 85% | 62.1% | 73.4% | **94.2%** | pass |
| A5 | unaffected probes, at least 95% | 99.9% | 100% | 100% | pass |
| A6 | no false stored knowledge | none | none | none | pass |

16 sampled lifetimes reran identically.

## Per world (not judged)

- A2 is pooled. Taken one world at a time, `k1` needs 28 affected episodes and `k5` 17.
- On `k1` the first-30 figure is 76%, barely over the pooled bar of 75%.
- Every judged world meets A4 (lowest `k1`, 92%).

## What this shows, and what it does not

- The learner was not changed between the attempts, and no world was added or dropped after a run.
- The authors were told the **shape** of rule the learner can express. This is adaptation on unseen
  rules of a known shape, not on arbitrary rules.
- The first attempt (`stage16/REPORT.md`) remains: on rules outside her representation the targets
  are far from met. Richer rules are left to later development.
- Worlds were written by agents of one model family. The novelty check compares rule outputs only.
- No separate replay with independent physics; that is planned for the examination.
