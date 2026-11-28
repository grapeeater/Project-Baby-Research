# Project Baby, Stage IX: formal gate results

**All six gates in `PROTOCOL.md` passed.** The owner subsequently approved Infant promotion. See [the promotion record](PROMOTION.md).

Formal lifetimes 9101-9110, run once from commit `3291d94`. Selected in development: `memory`,
hazard 0.001, threshold 0.995. 96,000 board runs, 37 minutes. Protocol committed (`d8a81cb`) before
development; no deviations from it.

## Gates

Brackets are 95% bootstrap intervals over the 10 lifetimes; reliability bounds are Wilson.

| Gate | Measured | Requirement | Result |
|---|---|---|---|
| G1 Reliability | 13 of 24,000 failed (0.054%), upper bound 0.093% | at most 0.5%, upper bound at most 1.0% | pass |
| G2 Cost, `binary` | 0.344 of control [0.344, 0.345] | upper bound at most 1.02 | pass |
| G2 Cost, `ternary` | 0.999 [0.998, 1.000] | upper bound at most 1.02 | pass |
| G2 Cost, `mixed` | 0.960 [0.955, 0.964] | upper bound at most 1.02 | pass |
| G2 Cost, `shift` | 0.560 [0.559, 0.561] | upper bound at most 1.02 | pass |
| G3 Late saving against `control` | 71.2% [71.2, 71.3] | lower bound at least 10% | pass |
| G3 Late saving against `blank` | 69.6% [69.5, 69.6] | lower bound at least 10% | pass |
| G4 No harm | 0 late `ternary` failures, cost as in G2 | 0 failures and G2 | pass |
| G5 Reliability, `shift` 200-399 | 3 of 2,000 (0.15%), upper bound 0.44% | at most 0.5%, upper bound at most 1.0% | pass |
| G5 Recovery | 19.15 on boards 450-599 against 21.76 on 150-199: ratio 0.880 [0.869, 0.890] | at most 1.05 | pass |
| G6 Integrity | committed first, run once, seeds disjoint, identical boards | all | pass |

Headline numbers were recomputed from the raw files by separate code and agree. The recovery ratio
is between 0.856 and 0.905 in every one of the 10 lifetimes.

## How much the G5 pass depends on its wording

| G5 recovery definition | Ratio | Would it pass? |
|---|---:|---|
| As approved for Stage IX: against her own boards 150-199, cheaper passes | 0.880 | yes |
| Same comparison, 5% in both directions (the Stage VIII reading) | 0.880 | **no** |
| Stage VIII's original: against `binary` lifetimes' boards 300-599 | 1.070 | **no**, limit 1.05 |

She ends up cheaper than before the change because she keeps learning: in uninterrupted `binary`
lifetimes, boards 450-599 cost 0.82 of boards 150-199 with no change at all. The approved gate asks
whether she regains what she had. It does not ask her to match a life that was never interrupted;
on that measure she is 7% more expensive.

The gate still separated the two designs: every `change` setting (no memory) failed the development
recovery check, with ratios of 1.07-1.11.

## What happens at a change (`shift`, mean over 10 lifetimes)

| Boards | 150-199 | 200-209 | 210-399 | 400-409 | 410-449 | 450-599 |
|---|---:|---:|---:|---:|---:|---:|
| `baby` cost | 21.8 | 48.6 | 49.8 | 37.5 | 21.8 | 19.1 |
| `control` cost | 62.1 | 49.7 | 49.8 | 62.2 | 62.0 | 62.3 |

Her mean probability of three states was 0.009 before board 200, 0.53 before board 203, and back to
0.042 before board 403. Every `shift` lifetime ended with two remembered worlds; in the two inspected
they were one two-state and one three-state.

## Failures

`baby` failed 13 boards. `control` failed none. `blank` failed 22 and `stage5` 489.

- **3 in `shift`, all board 200** (lifetimes 9101, 9105, 9109): the first three-state board after the
  change. That is 3 of 10 lifetimes. A learned shortcut is still exposed when the world changes.
- **10 in `mixed`**, all three-state boards. Boards, survivors and priors for every failure are in
  `results/summary.json` under `cells.<type>/<arm>.failures`.

Stage VIII had 4 failures. This setting uses a less cautious threshold (0.995 against 0.999), chosen
by the score because it is cheaper. `blank`, which learns nothing, also failed boards at this
threshold.

## Limits

- **What she remembers is small:** how often each of three rule sizes occurs, per remembered world.
- **Recall was tested in its easiest form:** the world that returns is the same kind as one she has
  stored. New kinds of world and gradual changes were not tested.
- **The design was informed by Stage VIII's formal results.** Its seeds here are new, but the shape of
  the shift is the same.
- The numbers 30, 10 and 0.1 and the caps in the memory rule were fixed in advance and never varied.
- In `mixed` worlds the saving is still small (4%).
- The 24,000 board runs in G1 cover 12,000 distinct boards, because lifetime types share seeds.
- The owner confirmed that an independent audit was performed. This report initially stated that no independent audit had been done. The separately located audit artifact is not included here. A later [aggregate check](audit/results_check.json) is included, with its scope and limits recorded.
