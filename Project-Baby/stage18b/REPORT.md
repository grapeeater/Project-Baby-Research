# Stage XVIII-b result: NOT PASSED (30 November 2026)

**P6 failed: one lifetime of 54 ended with one false fact in established knowledge. The registered
requirement is zero. Every other row passed. Stage XIX was not started** (fallback F6). No promotion
is requested. Stage XVIII's failure and the original transfer target's failure also stand.

One run at commit `551a04a`; learner, measures and thresholds frozen at `d0cdbf9`, before any fresh
world existed. Nine fresh eligible worlds, nine sets, seeds 99001-99006: 54 lifetimes per arm and
216 switching runs. Not independently audited yet.

## Rows

| Row | Requirement | Result | |
|---|---|---|---|
| P0 | 8 or more distinct worlds | 9 | passed |
| P1 | A on return: 90% or more, drop 5 or less | 97.9%, drop 2.1 (strict 92.3%) | passed |
| P2 | first 10 tasks back: 90% | 98.1% | passed |
| P3 | transfer | 9 D worlds; her 17.3 points [12.8, 21.7], ceiling 19.1 [14.7, 23.5], ratio 0.90 | passed |
| P4 | A's own memory after B and C: drop 3 or less | 100% to 98.3% | passed |
| P5 | wrong-world actions under 2% | 0.61% | passed |
| **P6** | **no false established fact; established knowledge alone 90% or more** | **1 false fact in 1 of 54**; alone 98.2-100% | **failed** |
| P7 | memory under 16,000,000 bytes | 13,967,238 | passed |
| P8 | rerun identical | 270 of 270 runs identical (`results/verify.txt`) | passed |
| P9 | switching after learning | 0 of 54 false; 98-99% as she acts and from established alone | passed |
| P10 | twin world | 0 of 54 false; A 98.1-99.4%, established alone 98.0-100% | passed |

Replay (`results/replay.txt`): 180,144 learning tasks and 358,560 questions with no learner, 0
disagreements, rows and figures recomputed equal.

P6's examination half is pooled, as registered; lifetime by lifetime, established knowledge alone
fell under 90% for some world in 6 of 54.

## What failed (described after the run; `results/after_run.txt`, `after_p6.txt`)

Lifetime `q7+q8+q9+q10`, seed 99006. D has A's prerequisites and locks with other choices, which
looks like A with a changed rule. In 53 of 54 lifetimes she gave D its own memory. In this one she
stayed in A's memory for 117 of 120 tasks in D and opened a second law there. At task 93 a choice
that is true in D and false in A became established in A's memory, and was still there at the end.
Her second law held 4 established choice rules, 1 of them false for A. Success in D that visit was
101 of 120.

This is not noise in the measure: two worlds were mixed in established knowledge. The rules that
guard it (rivals ruled out, a run of agreeing tasks) cannot help when the other world has never had
a memory of its own.

## Learning, knowledge retained, success and wrong assumptions

| | Lifetimes with false established | Facts established / held at end | Established alone | Task success | Tasks with a false assumption | Success without / with one | Failed actions per task, without / with |
|---|---|---|---|---|---|---|---|
| Lifetime | 1 of 54 | 5,267 / 5,418 | 98-100% | 95.3% | 1.6% | 96% / 32% | 0.5 / 7.9 |
| Switching after learning | 0 of 54 | 3,533 / 3,559 | 98-99% | 94.5% | 2.1% | 95% / 63% | 0.6 / 4.8 |
| Twin | 0 of 54 | 1,465 / 1,697 | A 98-100%, twin 52-75% | 88.8% | 22% | 93% / 73% | 0.8 / 3.1 |
| Every 12 from birth | 1 of 54 | 351 / 912 | **16-24%** | 77.1% | 19% | 81% / 62% | 2.1 / 4.2 |
| Every 6 from birth | 1 of 54 | 3 / 1,990 | **0%** | 64.1% | 73% | 79% / 59% | 2.4 / 4.7 |

Switching from birth is reported and not judged (the owner's decision): **it is an open weakness.**
At 6-task switching she establishes almost nothing. One 6-task and one 12-task lifetime still
established false facts (16 and 2 at most).

Failed actions directly explained by a false assumption: 128 (lifetime), 45 (after learning), 122
(twin), 969 (12), 1,864 (6).

## Against the Stage XVIII learner (same lifetimes, main lifetime only)

| | New | Stage XVIII |
|---|---|---|
| A on return | 97.9% | 99.5% |
| A after B and C | 97.9% | 99.5% |
| First 10 tasks back | 98.1% | 98.7% |
| Transfer gain | 17.3 | 17.6 |
| Task success | 95.3% | 95.3% |

**The new learner is a little worse than the old one on these.** What it buys is protection under
switching and twins, which this run did **not** compare on fresh worlds: the switching schedules were
run for the new learner only, as registered. The old-against-new comparison there exists on used
worlds only (`PROPOSAL.md`).

## Limits

- Authors: the same model as each other and the implementer; ten had one shell edit refused; one saw
  a few lines of the checking code in a traceback (its world was not used). `AUTHORS.md`.
- One world (q6) was rejected as a copy of an earlier fresh one, so styles are not independent.
- The establishment and identification rules and their constants are written, tuned on used worlds.
- A twin is indistinguishable until something contradicts her.
- Unfamiliar rule shapes were not tested.

## What it would take

q1-q12 are now used. A new attempt needs development on used worlds, a registration the owner
approves and new fresh worlds. The specific gap: a second law should not become established in a
memory unless it can be told apart from a different world sharing that memory's prerequisites.
No such change has been made or tried.

## Correction added after the run (30 November 2026, documentation only)

`PROPOSAL.md` section 1, which the owner approved, says the confirming run is "4 tasks, or 8 while
the memory is young". The registered and tested code uses 8 in both cases (`STREAK = 8`,
`YOUNG_STREAK = 8`): the value was raised during development (`DEVELOPMENT.md`, protect-25) and
that sentence was not updated. No code, result or verdict changes.
