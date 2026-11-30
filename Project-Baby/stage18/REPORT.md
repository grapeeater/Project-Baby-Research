# Stage XVIII result: not passed (29 November 2026)

**P3, the revised transfer row, failed. Every other row passed. Stage XIX was not started**
(fallback F7).

One run, commit `37e38bc` (learner frozen at registration, `8b2ee7c`), on four fresh eligible worlds
`p5`-`p8`, four lifetime sets (their rotations), seeds 98001-98012: 48 lifetimes per arm. Twelve
rerun lifetimes reproduced exactly. The replay ran 92,160 learning tasks and 255,360 examination
questions through the worlds with 0 disagreements (`results/replay.txt`). Not audited.

## Registered rows

| Row | Requirement | `new` | Strict reading | `previous` | `wiped` | |
|---|---|---|---|---|---|---|
| P0 | at least 4 usable sets | 4 | | | | passed |
| P1 | on return, before practice: at least 90%, drop at most 5 | 99.6%, drop 0.4 | 95.2%, drop 4.8 | 0% | 0% | passed |
| P2 | first 10 tasks back at least 90% | 97.7% (first task 79%) | | 35% | 39% | passed |
| P3 | transfer, revised | see below | same | | | **failed** |
| P4 | A after B and C: drop at most 3 | 0.4 | 4.8 | 100 | 100 | passed |
| P5 | wrong-world actions under 2% | 0.33% | | 71% | 60% | passed |
| P6 | no false stored knowledge | none | | 91,050 | none | passed |
| P7 | memory under 16,000,000 bytes | 11,705,966 | | 9,575,672 | 11,679,956 | passed |
| P8 | rerun lifetimes identical | yes | | | | passed |

## P3

| | Tasks to 90% in D | Tasks saved | Saving | 95% lower bound |
|---|---|---|---|---|
| New learner | 25 | | | |
| `truth` | 19 | 6 | 24% | 9.5% |
| Her | 20 | 5 | 20% | **0%** |

| Condition | Result |
|---|---|
| measurable | yes |
| she reaches 90% | yes, at 20 |
| at least 80% of `truth`'s tasks saved | yes: 5 of 6 (83%) |
| 95% lower bound of her saving above zero | **no: exactly zero** (4.8% of resamples save nothing or less; at most 2.5% would pass) |

**Original target** (at most half, lower bound over 25%): failed, 20 against 25.

The protocol said beforehand that this row can fail by chance because a pooled curve crossing 90% is
jumpy. That does not change the verdict, and no other measure takes its place (F3, F7).

### Described after the run (not registered, changes nothing; `results/after_run.txt`)

- The fresh worlds' choice rules are much harder than the used ones: the new learner needed 25 tasks
  (14 in development) and even `truth` saved only 24% (43-50% in development).
- It is very uneven across the four D worlds (her / `truth` / new): 24/24/21, 7/7/18, 27/24/28,
  7/6/never. In one of them knowing the true rules did not help at all.
- Averaged over D tasks 0-30 she solved 70.3% of questions, `truth` 71.6%, the new learner 59.1%;
  she was ahead of the new learner in 39 of 48 lifetimes. This suggests a real but smaller benefit
  than the registered target needed to show reliably. It is not a pass.

## Weaknesses, measured on the fresh worlds

These are not judged by any row.

| Schedule, 8 lifetimes each | Ended with false facts in a kept memory | Most false facts | Longest in working notes |
|---|---|---|---|
| A B C A D, 120 tasks a visit | 0 | 0 kept | 6 tasks |
| A and B flickering every 3 tasks | 0 | 0 kept | 5 tasks |
| A, B, C cycling every 12 tasks | **2** | 118 | 25 tasks |
| Twin (A's choices, B's prerequisites and locks) | **7** | 120 | 120 tasks |

- **The 12-task cycling case is not fixed.** In development it ended corrupted in 0 of 22 lifetimes
  after the fix; on fresh worlds 2 of 8 did. The cause has not been traced. P6 passed because the
  registered schedule has long visits: it does not show that misfiling cannot become permanent.
- **Twin worlds** corrupt her memory, as in development.
- **Temporary misfiling** also happens in the registered schedule: false facts in working notes in
  1.2% of tasks, at most 39 at once, for at most 10 tasks in a row.
- **Unfamiliar rule shapes** were not part of this run. In development some are only partly learned
  and leave wrong beliefs (`DEVELOPMENT.md`).

## Kept

Inside one fresh world she was exactly the Stage XVII learner in 12 of 12 lifetimes: every learning
action, stored fact and examination answer. Earlier stages' results, worlds and commits are
unchanged.

## Limits of this evidence

- Four fresh worlds, not eight: `p1`-`p4` failed eligibility on the lock-task check. The four sets are
  rotations of the same four.
- Two author agents wrote the four worlds, with two exposures recorded before the run (`AUTHORS.md`).
- The thresholds and checks that choose between memories were tuned on used worlds.

## What it would take

`p5`-`p8` are now used. A new attempt needs development on used worlds, a new registration the owner
approves, and new fresh worlds. Nothing from this run can be re-judged under a new rule.
