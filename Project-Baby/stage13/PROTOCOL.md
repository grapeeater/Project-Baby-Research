# Stage XIII protocol: Child, revised requirements

Committed after a feasibility check on **previously used data only**, and **before any fresh
environment was written or any final run**. The owner approved revising the Child requirements on
2026-11-28, following the Stage XII audit.

## Learner

Stage XII's learner, plus a second tier of prerequisite explanations built only when every familiar
explanation has died: a signed sum of the two targets' attributes with the set of its values that
count, induced from proven pairs (one or two such conditions). Only actions establish knowledge.

Before each probe she states whether she is **confident**: an explanation exists (or facts cover the
scene), explanations agree on every pair in it, and each needed choice is clearly known.

## Feasibility (used data)

Tier 2, built from the facts Stage XII had recorded, recovers `s2`'s rule exactly in 12 of 12 worlds
(also `s1`, `alpha`; `toddler` 11 of 12; not `beta` or `s3`, which tier 1 solves). Whole lifetimes on
`alpha`, `beta`, `toddler`, `s1`, `s2`, `s3`, Stage XI `sealed`: all 30 of 30 on both probe kinds,
0 false stored rules.

## Environments

Interface and physics: `stage11/env.py`. Eight fresh families `f1`-`f8`, written by four separate
agents (two each) that see only `env.py`. Not read or run by the implementation session before the
freeze. Familiar: `alpha`, `beta`, `toddler`; `s2` is run and reported, not graded.

**Reachability** is decided by a checker given the complete true rule over all 4,096 target pairs: a
rule is reachable if some explanation in the language equals it exactly. Stage XII reach = tier 1
(one or two comparisons, or a lookup). Stage XIII reach = tier 1 or tier 2. A family is reachable if
every one of its final seeds is.

## Runs

Final lifetimes 80001-80012, run **once**. Development 70001-70012 on used families only.
Conditions, probes and "affected" as Stage XII. Arms: `baby` (all conditions); `previous` (Stage XII
learner, fresh families, `stable`); `blank` (`stable`); `conventional` (`alternate`).

## Requirements (all must pass)

95% intervals: bootstrap over the 12 lifetimes (10,000 draws, seed 80000). "Reachable fresh" means
`f1`-`f8` families reachable by the checker. Probes are `compose` and `trap`.

| Gate | Requirement |
|---|---|
| H1 Breadth | At least 5 of the 8 fresh families reachable, at least 1 of them beyond Stage XII reach |
| H2 Competence | Reachable fresh: probe success at least 85% pooled and at least 75% in each family |
| H3 Expanded reasoning | Reachable fresh beyond Stage XII reach: `baby` minus `previous` probe success at least 20 points, lower bound above 0 |
| H4 Adaptation | Reachable fresh, pooled: affected episodes 150-179 of `change` at least 85%; `unaffected` after change at least 85%; returning-world success (as Stage XII G5) at least 80% |
| H5 Preserved abilities | `alpha`, `beta`, `toddler`: each probe cell at least 95%, affected late at least 90%, returning at least 80%; pooled over all graded families, `conventional` has at least 10% more failed affected episodes in `alternate` 120-179 than `baby`, lower bound above 0 |
| H6 No empty caution | Reachable fresh and familiar: confident on at least 80% of probes, and confident probes succeed at least 90% |
| H7 Honest uncertainty | Unreachable fresh families: confident probes succeed at least 85% (passes if she is never confident there) |
| H8 Honest knowledge | No false stored choice rule or prerequisite fact in any arm |
| H9 Integrity | `blank` under 50% on every graded probe cell; independent replay agrees; probes new; Stage IX-XII tests pass; peak learned memory including shared tables under 16,000,000 bytes |

Unreachable families carry no success requirement. Retention across different worlds is reserved for
Adolescent.

## Reporting

Report all gates, per-family reachability and success, and limitations. Then independent audit by
Fable. **No promotion without the owner's approval.** No remote changes.
