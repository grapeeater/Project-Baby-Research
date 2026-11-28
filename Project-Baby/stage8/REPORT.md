# Project Baby, Stage VIII: formal result

**Baby is not promoted to Infant. She remains a newborn.** Five of the six gates passed. G5
(adaptation) failed: after three-state boards stopped appearing, she did not regain her two-state
efficiency.

Formal lifetimes 9001-9010, run once from commit `b3a853e` with threshold 0.999 and discount 1.0
(selected under the amended rule in `AMENDMENT.md`). 96,000 board runs, 26 minutes.

## Gates

Brackets are 95% bootstrap intervals over the 10 lifetimes, except G1 and G5 reliability (Wilson).

| Gate | Measured | Threshold | Result |
|---|---|---|---|
| G1 Reliability | 4 of 24,000 failed (0.017%), upper bound 0.043% | at most 0.5%, upper bound at most 1.0% | pass |
| G2 Cost, `binary` | 0.494 of control [0.493, 0.495] | upper bound at most 1.02 | pass |
| G2 Cost, `ternary` | 0.9998 [0.9986, 1.0009] | upper bound at most 1.02 | pass |
| G2 Cost, `mixed` | 0.9978 [0.9969, 0.9987] | upper bound at most 1.02 | pass |
| G2 Cost, `shift` | 0.864 [0.863, 0.866] | upper bound at most 1.02 | pass |
| G3 Late saving against `control` | 58.8% [58.7, 58.9] | lower bound at least 10% | pass |
| G3 Late saving against `blank` | 58.4% [58.3, 58.5] | lower bound at least 10% | pass |
| G4 No harm | 0 late `ternary` failures, cost as in G2 | 0 failures and G2 | pass |
| G5 Reliability, boards 200-399 | 4 of 2,000 (0.2%), upper bound 0.51% | at most 0.5%, upper bound at most 1.0% | pass |
| **G5 Recovery, boards 450-599** | **61.90 against 25.60, ratio 2.417 [2.412, 2.422]** | **within 5%** | **FAIL** |
| G6 Integrity | committed first, run once, seeds disjoint, identical boards | all | pass |

Headline numbers were recomputed from the raw files by separate code and agree.

## Why adaptation failed

At discount 1.0 the prior never forgets. The 200 three-state boards stay in the counts for the rest
of the life, so Baby's three-state probability falls only by dilution:

| Before board of `shift` | 200 | 210 | 250 | 400 | 450 | 599 |
|---|---:|---:|---:|---:|---:|---:|
| Learned probability of three states | 0.006 | 0.051 | 0.201 | 0.498 | 0.443 | 0.333 |

The shortcut needs that probability to be very small. Across all two-state boards:

| Probability before the board | under 0.005 | 0.005-0.01 | 0.01-0.02 | 0.02-0.05 | 0.05-0.1 | 0.2 and over |
|---|---:|---:|---:|---:|---:|---:|
| Mean cost | 26.3 | 32.7 | 39.2 | 46.6 | 52.9 | 61.8-62.0 |

At 0.33, Baby therefore paid the same as the exact control. By dilution alone, getting back under
0.005 would take tens of thousands of boards.

This was foreseeable once discount 1.0 was selected. The amendment recommended by this
implementation session chose it (it was the cheaper of the two one-failure settings), and the
consequence for G5 was not raised then. Discount 0.98 at threshold 0.999 was not run formally, so
whether it would have passed is unknown.

## Baby's failures

All four are in `shift`, within the first 15 boards after three-state boards began.

| Lifetime | Board | Cost | Rules left | Wrong of 3,159 | Prior (1, 2, 3 states) before the board |
|---|---:|---:|---:|---:|---|
| 9005 | 214 | 63 | 4 | 199 | 0.0046, 0.926, 0.070 |
| 9006 | 200 | 35 | 46 | 132 | 0.0049, 0.989, 0.0057 |
| 9006 | 213 | 54 | 4 | 520 | 0.0046, 0.935, 0.061 |
| 9007 | 202 | 39 | 19 | 542 | 0.0049, 0.980, 0.015 |

`blank` and `control` had no failed boards. `stage5` failed 543: 289 of 6,000 in `ternary` (4.8%),
161 in `mixed` and 93 in `shift`. Each is listed in `results/summary.json` under
`cells.<type>/<arm>.failures`.

## What did work

- **She learned the prior.** At the end of life her three-state probability was within 0.0033 of the
  true share in every lifetime. No self-confirming drift appeared.
- **The saving came from experience.** `blank`, the same code with learning disabled, cost about the
  same as the control on `binary` (61.64 against 62.25). Baby fell from 49.7 per board in her first
  50 boards to 24.4 in her last 50.
- **She refused the shortcut where it was unsafe.** In `ternary` lifetimes she matched the control
  with no failures.

## Limits and surprises

- The benefit needs a world that is almost entirely two-state. In `mixed` she saved 0.2%.
- A learned shortcut is exposed to a change of world: all her failures came right after one.
- The late two-state saving (59%) is far larger than the 19% the audit measured for the fixed
  Stage V prior.
- The 24,000 board runs in G1 cover 12,000 distinct boards, because lifetime types share seeds.
  The four failures are four different boards.

## Deviations from the handoff

1. **Selection rule changed after development.** No setting had zero failed boards. The owner
   approved "fewest failures, then cheapest" before the formal run (`AMENDMENT.md`).
2. **One unit test is an expected failure.** A uniform prior does fail the known board at threshold
   0.99. The handoff states otherwise without naming a threshold.
3. **Unstated details** (interval percentiles, G2 over all boards, G5 judged on its estimate) were
   fixed in code and committed before the formal run.
4. **Promotion authority** moved to this session by the owner's direction. No promotion results.
5. **Development ran before the first commit.** The only later change to `study.py` was adding two
   files to the list that must be committed. `learner.py` did not change.
6. **No independent audit** of the code or numbers has been done.

## Learning curves: mean cost per board

### `binary`

| Boards | baby | blank | stage5 | control |
|---|---:|---:|---:|---:|
| 0-49 | 49.7 | 61.7 | 50.5 | 62.2 |
| 50-99 | 39.5 | 61.9 | 50.7 | 62.4 |
| 100-149 | 34.3 | 61.5 | 50.3 | 62.2 |
| 150-199 | 32.3 | 61.7 | 50.6 | 62.3 |
| 200-249 | 30.2 | 61.6 | 50.6 | 62.2 |
| 250-299 | 29.4 | 61.8 | 50.7 | 62.4 |
| 300-349 | 27.4 | 61.7 | 50.7 | 62.2 |
| 350-399 | 26.5 | 61.4 | 50.4 | 62.1 |
| 400-449 | 26.0 | 61.8 | 50.6 | 62.3 |
| 450-499 | 24.7 | 61.7 | 50.6 | 62.3 |
| 500-549 | 24.5 | 61.4 | 50.3 | 62.1 |
| 550-599 | 24.4 | 61.5 | 50.4 | 62.2 |

### `ternary`

| Boards | baby | blank | stage5 | control |
|---|---:|---:|---:|---:|
| 0-49 | 49.7 | 49.9 | 48.7 | 49.7 |
| 50-99 | 49.9 | 50.0 | 48.4 | 49.9 |
| 100-149 | 49.3 | 49.4 | 48.6 | 49.2 |
| 150-199 | 50.1 | 50.2 | 48.5 | 50.2 |
| 200-249 | 49.3 | 49.4 | 48.3 | 49.3 |
| 250-299 | 49.9 | 49.9 | 48.3 | 49.8 |
| 300-349 | 49.6 | 49.7 | 48.6 | 49.7 |
| 350-399 | 49.5 | 49.6 | 48.3 | 49.6 |
| 400-449 | 50.0 | 50.1 | 48.7 | 49.9 |
| 450-499 | 49.6 | 49.8 | 48.6 | 49.6 |
| 500-549 | 49.8 | 49.7 | 48.9 | 49.9 |
| 550-599 | 49.8 | 49.9 | 48.3 | 49.8 |

### `mixed`

| Boards | baby | blank | stage5 | control |
|---|---:|---:|---:|---:|
| 0-49 | 55.8 | 55.7 | 49.5 | 55.9 |
| 50-99 | 56.1 | 55.9 | 49.5 | 56.2 |
| 100-149 | 55.4 | 55.3 | 49.5 | 55.4 |
| 150-199 | 56.1 | 55.9 | 49.4 | 56.2 |
| 200-249 | 55.6 | 55.4 | 49.4 | 55.7 |
| 250-299 | 55.7 | 55.5 | 49.3 | 55.8 |
| 300-349 | 55.5 | 55.4 | 49.5 | 55.7 |
| 350-399 | 55.4 | 55.3 | 49.2 | 55.6 |
| 400-449 | 56.5 | 56.4 | 49.5 | 56.6 |
| 450-499 | 56.1 | 56.0 | 49.7 | 56.1 |
| 500-549 | 55.5 | 55.4 | 49.6 | 55.8 |
| 550-599 | 55.8 | 55.6 | 49.3 | 55.9 |

### `shift`

| Boards | baby | blank | stage5 | control |
|---|---:|---:|---:|---:|
| 0-49 | 49.7 | 61.7 | 50.5 | 62.2 |
| 50-99 | 39.5 | 61.9 | 50.7 | 62.4 |
| 100-149 | 34.3 | 61.5 | 50.3 | 62.2 |
| 150-199 | 32.3 | 61.7 | 50.6 | 62.3 |
| 200-249 | 49.4 | 49.4 | 48.3 | 49.3 |
| 250-299 | 50.0 | 49.9 | 48.3 | 49.8 |
| 300-349 | 49.8 | 49.7 | 48.6 | 49.7 |
| 350-399 | 49.6 | 49.6 | 48.3 | 49.6 |
| 400-449 | 61.8 | 61.8 | 50.6 | 62.3 |
| 450-499 | 62.0 | 61.7 | 50.6 | 62.3 |
| 500-549 | 61.8 | 61.4 | 50.3 | 62.1 |
| 550-599 | 61.8 | 61.5 | 50.4 | 62.2 |
