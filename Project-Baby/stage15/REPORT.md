# Stage XV results: belief testing and stated confidence

Run once from `2b2731a` on 2026-11-28, new seeds on previously used worlds: 240 reachable and 72
unexplained-world lifetimes per learner. 15 minutes. **Four rows passed, two failed.** No promotion
follows from this stage. Not audited.

| Row | Requirement | Child | Stage XV | Result |
|---|---|---|---|---|
| S1 | wrong belief at the end, at most 1% of lifetimes | 2 of 240 | **0 of 240** | pass |
| S2 | testable false belief tested by third chance, at least 90% | 98.4% | 100% (248) | pass |
| S3 | failed actions per training episode, at most 0.6 | 0.95 | **0.44** | pass |
| S4 | each confidence level (100+ probes) within 10 points | none | two levels outside | **FAIL** |
| S5 | speaks up where proven facts suffice, at least 80% | 0% | 45% (99.5% right) | **FAIL** |
| S6 | reachable probes at least 95%, no false knowledge | 99.96% | 100%, none false | pass |

## Confidence levels

| Level | Probes | She states | Actually succeeds |
|---|---:|---:|---:|
| low | 1,321 | 0.6% | 0% |
| every expected step proven, no explanation | 1,079 | 34.6% | 45.8% |
| an explanation covers the plan | 182 | 72.5% | 100% |
| high | 9,898 | 97.4% | 99.8% |

Both misses are caution, not overclaiming: she says less than she achieves. The third level had only
39 probes in feasibility, where it was already 22 points off; here it had enough probes to count.

## S5

In worlds she cannot explain, the grader knows when her proven facts cover a task. She cannot tell
that from a task with one undiscovered prerequisite, so she hedges. Feasibility predicted this
failure (47%). Seven tuning passes changed how she rates what she knows, not how she could find out
whether a step is missing. It remains open and is part of the Adolescent examination (J4).

## Around a rule change (reported, not judged; seeds 93001-93012)

| Success on affected tasks | Child | Stage XV |
|---|---:|---:|
| first 30 episodes after the change | 68.4% | **87.8%** |
| last 30 episodes | 96.7% | 99.7% |

This bears on Stage XVI, whose targets are 75% and 95%. It was measured on four reachable used
worlds, so it is not evidence that the targets are met on unseen ones.

## Integrity and limits

- 16 sampled lifetimes rerun with identical records. No false stored rule or fact in either learner.
- All worlds had been seen; only seeds were new. The confidence rule was tuned on these worlds.
- No separate replay with independent physics for this stage; that is planned for the examination.
- She is slower to compute: broader explanations are now consulted during learning.
- Raw development runs are in `dev/`, the final records in `results/final-1.json`.
