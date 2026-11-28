# Stage XII audit

Written 2026-11-28 by a Fable session outside the implementation session. Read-only: no code, result or
gate was changed, and no final lifetime was rerun. Scripts are in this folder.

**Verdict: the report is correct. G1, G3, G4 and G5 failed. Child is not earned.**

## What was checked

| Check | Result |
|---|---|
| Every episode and probe replayed through `stage11/env.py` from the logged actions (`recompute_gates.py`) | 2,576,274 actions, 0 disagreements in advances, success flags or affected flags |
| Gates G1-G7 recomputed from the raw records with separate code | Every figure matches `REPORT.md` |
| Gates committed before the learner (`b95d5f6` before `f80635f`) | Yes |
| Whether each family's prerequisite rule can be written in the learner's language (`expressibility_and_evidence.py`) | See below |

The replay uses the project's own `env.py`, so it checks the records against the physics, not the
physics itself. Not verifiable from files: that `s1`-`s3` were unread before the freeze, and that the
final run was issued once.

## Recomputed figures

| Gate | Recomputed |
|---|---|
| G1 | pooled 70.3%. `compose` / `trap`: `s1` 98.5 / 98.8, `s2` 11.0 / 13.8, `s3` 100 / 100 |
| G3 | pooled 79.8%: `s1` 98.8, `s2` 45.3, `s3` 98.8 |
| G4 | after the change: `s1` 99.6, `s2` 66.0, `s3` 100 |
| G5 | `s1` 98.6, `s2` 71.5, `s3` 93.1, `alpha` 100, `beta` 97.2, `toddler` 100 |
| G6 | failed affected episodes 4.28 (`baby`) against 11.91 (`conventional`) |
| G7 | 0 false rules, 0 false facts |

## Findings beyond the report

1. **The result is decided entirely by whether the rule is in her language.** Exact check over all 4,096
   target pairs: `alpha`, `beta`, Stage XI `sealed`, `s1` and `s3` are each a conjunction of two of her
   comparisons in 24 of 24 seeds. `s2` is not a conjunction of any number of them in any seed. Every
   expressible family scored 98.5% or more; the inexpressible one scored 11-14%. (`toddler` is not
   expressible as a conjunction either; it is solved by the separate lookup form.)
2. **Evidence was not the bottleneck in `s2`.** At the end of each `s2` stable lifetime she held about
   104 proven prerequisites and 700 proven non-prerequisites, of 424 true pairs. If her comparisons
   are allowed "less than" and "greater than" as well as "equals", exactly one explanation of one or
   two comparisons is consistent with those facts in 24 of 24 lifetimes, and it is the true rule.
   That wider language was chosen knowing `s2`, so it shows the evidence was sufficient, not that the
   wider language is general.
3. **`conventional` is identical to `baby` on every `compose`, `trap` and `unaffected` cell.** Contextual
   memory matters only when the world changes, where it matters a lot (G5, G6).
4. **`s2` G4 is not a retention failure.** The same tasks scored 59.4% before the change and 66.0%
   after. She never learned them.
5. **`blank` scored 0% on all twelve probe cells**, so the validity check cannot fail, as the report says.
6. **Rebuilding confirmed:** in `s2` stable lifetimes she constructed explanations 100.8 times on average
   and ended with none.

## A generic alternative, measured on her own facts (`value_set_check.py`)

A learner given no comparison at all: for each sum-or-difference of attributes it records which values
occur on proven prerequisites, then keeps the fewest such restrictions that exclude every proven
non-prerequisite.

| Family | Precision | Recall | Exactly right |
|---|---:|---:|---:|
| `s2` | 100% | 99% | 8 of 24 |
| `toddler` | 100% | 96% | 22 of 24 |
| `s1` | 73% | 44% | 7 of 24 |
| `alpha` | 78% | 46% | 7 of 24 |
| `s3` | 57% | 25% | 0 of 24 |
| `beta` | 42% | 12% | 0 of 24 |

It reaches the two families her comparison language cannot, and does much worse on the four it can.
Generality costs evidence. This learner was also designed after seeing `s2`. On the solved families
she may have gathered fewer facts because she no longer needed them, which would understate it there.
