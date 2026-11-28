# Stage IX protocol

Written 2026-11-28 and committed **before any Stage IX development or formal run**.

It was designed with knowledge of Stage VIII's results. Its development and formal lifetimes are new.

## Question

Can one persistent Baby keep a deep learned shortcut while the world is stable, drop it quickly when
the world changes, and get it back when the old world returns?

## World, arms and measurements

As in `stage8/HANDOFF.md`: 80-unit budget, menu of words up to length 4, query cost `len + 1`, scoring
on all 3,159 words of length 5-7, a board is failed if any prediction is wrong. 600 boards per
lifetime; types `binary`, `ternary`, `mixed`, `shift` (boards 0-199 two-state, 200-399 three-state,
400-599 two-state). Arms on identical boards: `baby`, `blank` (prior reset to uniform before every
board), `stage5`, `control`.

- Development lifetimes: 8101, 8102, 8103.
- Formal lifetimes: 9101-9110. Run **once**.

## What changes from Stage VIII

The board learner is Stage VIII's, unchanged. Only the lifetime prior over rule size is replaced.
There is no forgetting rate.

After each board, the evidence for size `s` is `surviving rules of size s / all rules of size s`.

**`change` (README option 2).** Several hypotheses about when the current world began, each with its own
counts starting at (1, 1, 1). Before every board a new one starts with probability `hazard`. After the
board each is reweighted by how well it predicted the evidence, then adds its posterior to its counts.
Her prior is the weighted average.

**`memory` (README option 3).** The same, but a new hypothesis may start fresh (half of `hazard`) or from
a remembered world (the other half, shared equally). A world is remembered from the heaviest
hypothesis once it is 30 boards old, using its counts from 10 boards earlier so that the first boards
of the next world do not contaminate it. A hypothesis within 0.1 of a remembered world (every size
probability) is treated as that world. A memory is only replaced by a deeper one.

Fixed, not tuned: at most 64 hypotheses and 4 remembered worlds; the numbers 30, 10 and 0.1 above.

## Development grid

Mechanism {`change`, `memory`} x hazard {0.001, 0.003, 0.01} x threshold {0.995, 0.999}: 12 settings, each
on all four types of the three development lifetimes (7,200 boards).

## Selection rule

A setting is **eligible** only if, on development point estimates, all of these hold:

| | Requirement |
|---|---|
| E1 | At most 18 failed boards of 7,200 (0.25%, half the G1 allowance) |
| E2 | At most 3 failed boards of 600 in `shift` boards 200-399 |
| E3 | No failed board in `ternary` boards 300-599 |
| E4 | `baby` / `control` mean cost at most 1.02 in every type |
| E5 | `binary` boards 300-599: at least 10% cheaper than `control` and than `blank` |
| E6 | Recovery ratio at most 1.02 |

**Recovery ratio** = mean cost on `shift` boards 450-599 / mean cost on `shift` boards 150-199.

Among eligible settings choose the lowest **score**:

    score = (baby cost / control cost, all boards) + max(0, recovery ratio - 1) + 100 x (failed / 7200)

One failed board weighs about as much as 1.4% of cost or recovery. Ties: higher threshold, then smaller
hazard, then `change`.

**If no setting is eligible, nothing is selected and the formal lifetimes are not run.** Any change to
this rule needs the owner's approval and a new commit, and the report must say so.

The chosen setting is written to `selection.json` and committed before the formal run.

## Gates (all must pass)

Intervals: bootstrap over the 10 formal lifetimes, 10,000 draws, 95% (2.5th and 97.5th percentiles,
generator seed 80000). Wilson bound with z = 1.96. "Late" means boards 300-599.

| Gate | Requirement |
|---|---|
| G1 Reliability | Failed `baby` boards across all lifetimes and types: at most 0.5%, upper Wilson bound at most 1.0% |
| G2 Not worse than conventional | In every type, upper bound of paired `baby` / `control` mean cost at most 1.02 |
| G3 Learns from experience | `binary`, late: lower bound of saving at least 10% against `control` and against `blank` |
| G4 No harm | `ternary`: no failed late board, and G2 holds |
| G5 Adapts | G1's two limits hold inside `shift` boards 200-399, **and** the recovery ratio is at most 1.05 |
| G6 Integrity | Settings committed first; formal run once; development and formal seeds disjoint; identical boards across arms |

**G5 amendment, approved by the owner before any Stage IX run.** Stage VIII compared `shift` boards
450-599 with her cost in an uninterrupted `binary` lifetime. `stage8/README.md` explains why no learner
could pass that. The comparison is now with her own boards 150-199. The owner also ruled that being
cheaper than before passes, so the 5% limit is one-sided. It is judged on the point estimate; the
interval is reported. All other gates are as in `stage8/HANDOFF.md`.

## Reporting

Report gate results only. **No promotion is declared by the implementation session.**
