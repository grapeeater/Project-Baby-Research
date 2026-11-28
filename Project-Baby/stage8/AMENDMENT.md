# Stage VIII amendment and deviations

Written 2026-11-28, after development and **before any formal lifetime (9001-9010) was run**.
`HANDOFF.md` is left unedited.

## 1. Selection rule (amended, approved by the owner)

Original rule: pick the cheapest setting with zero failed boards in development.

Result: no setting qualified (`development/development.json`, 7,200 boards per setting).

| Threshold | Discount | Failed boards | Mean cost |
|---|---|---|---|
| 0.99 | 1.0 | 37 | 40.38 |
| 0.99 | 0.98 | 12 | 41.62 |
| 0.995 | 1.0 | 19 | 42.16 |
| 0.995 | 0.98 | 5 | 44.16 |
| 0.999 | 1.0 | 1 | 46.37 |
| 0.999 | 0.98 | 1 | 49.82 |

Amended rule: fewest failed development boards, then cheapest. It selects **threshold 0.999, discount 1.0**.

This rule was chosen after the development results were seen. The one remaining development failure
is known: `shift` lifetime 8002, board 200, the first three-state board after 200 two-state boards.

## 2. What does not change

Gates G1-G6, their numbers, the arms, the board streams, the formal lifetimes and "run formal once"
are exactly as in `HANDOFF.md`. All six gates must pass. In particular G1 (at most 0.5% failed boards,
Wilson upper bound at most 1.0%) and G4 (no failed late ternary board) are not relaxed.

## 3. Unit test that the handoff states incorrectly

The handoff asks that a (1, 1, 1) prior not fail `_board(700007, "ternary", 2)`. It names no threshold.
This holds at 0.995 and 0.999. It is false at 0.99 (451 wrong words): one constant rule still holds
99.49% of the weight against 108 three-state rules. The 0.99 case is kept as an expected failure.
The learner was not altered to make it pass.

## 4. Readings fixed in the code where the handoff is silent

- Intervals are the 2.5th and 97.5th bootstrap percentiles (10,000 draws, generator seed 80000).
  A paired ratio is the ratio of summed costs over the resampled lifetimes.
- G2 uses all 600 boards of each lifetime.
- G5's "within 5%" names no bound, so it is judged on the point estimate, in both directions.
  The interval is reported.
- The Wilson bound uses z = 1.96.
- Lifetime types with the same `L` share board seeds, so some boards recur across types. The 24,000
  board evaluations in G1 are therefore not 24,000 independent boards. The report states the number
  of distinct boards.

## 5. Promotion authority

The handoff reserves promotion for a later auditing review. On 2026-11-28 the owner directed that this
implementation session promote Baby to Infant if she legitimately qualifies. The standard for
qualifying is the six gates above. The code and numbers have had no independent audit.
