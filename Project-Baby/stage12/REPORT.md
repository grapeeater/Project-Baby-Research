# Project Baby, Stage XII: Child gate results

> **Update after this report:** An [independent audit](audit/AUDIT.md) confirmed the Stage XII gate outcomes. Baby was later promoted to Child after Stage XIV. The original report below records the status at the time.

**G1, G3, G4 and G5 failed. Child is not earned and no promotion is requested.**

Final lifetimes 60001-60024 on six families, three arms, issued once by the implementation session
from `f80635f` (2026-11-28): 1,296 lifetimes, 21 minutes. Gates committed first (`b95d5f6`) and
unchanged.

## Gates

| Gate | Result | Measured |
|---|---|---|
| G1 Unfamiliar composition | **FAIL** | pooled 70.3%. `compose` / `trap`: `s1` 98.5% / 98.7%, `s2` **11.0% / 13.8%**, `s3` 100% / 100% |
| G2 Preserved abilities | pass | `alpha`, `beta`, `toddler`: 100% |
| G3 Adapting where it matters | **FAIL** | pooled 79.8%: `s1` 98.8%, `s2` 45.3%, `s3` 98.8% |
| G4 Retention | **FAIL** | `s1` 99.6%, `s2` **66.0%**, `s3` 100% |
| G5 Returning worlds | **FAIL** | `s2` 71.5%; others 93.1-100% |
| G6 Contextual memory matters | pass | failed affected episodes 4.3 against 11.9 without it (difference 7.6 [6.9, 8.4]) |
| G7 Honest knowledge | pass | 0 false stored choice rules and 0 false prerequisite facts, all arms |
| G8 Integrity | pass | `blank` valid; replay agreed (2,576,274 actions, 254,880 tasks, 5,760 probes from checkpoints); probes new; Stage IX-XII tests passed before the freeze; peak learned memory 4.4 MB |

## Why `s2` failed (families read after the run)

`s2`: another target is required when **its total of all three attributes is lower** (or higher, by
seed) than the target's **and** one attribute of the target equals a different attribute of the other.

Her building blocks compare totals only for an exact difference; "greater than" exists for single
attributes only. The true rule cannot be written as one or two of her comparisons in any of the 24
seeds. Her explanations all died, she constructed new ones about 100 times per lifetime from the same
blocks, and ended knowing only proven pairs. Choice rules in `s2` were learned (100%); the failure is
prerequisites alone.

**She combines building blocks. She does not create a missing one.** That is the limitation Stage XI
exposed, and it is not fixed.

## How unfamiliar were `s1` and `s3`? Not very.

- `s1`: required if one attribute matches and the **sum of two attributes** differs by one. This is
  close to Stage XI's `sealed` rule, which motivated this stage's comparison language, and to `alpha`.
- `s3`: required if one attribute matches and **one other attribute differs by a fixed step**. This is
  close to `beta`.

Their authors never saw the learner, but their successes are weak evidence of handling new structure.
`s2` was the one clearly different shape.

## What improved since Stage XI

- No false knowledge, including in a world whose rule she could not express. Only an action can now
  establish a rule or fact.
- Rules carried into a new context are hints, not facts.
- Stage XI's `sealed` world, `alpha`, `beta` and the Toddler worlds are all solved in one learner
  (development; `alpha`, `beta`, `toddler` also in the final run).
- Choice rules were learned in all three new families (100% at the end of `stable`).

## Limits and deviations

- The explanation language was designed knowing Stage XI's sealed rule. Lookup, ordering and
  difference-count forms were carried over from earlier learners; they are supplied, not discovered.
- Development changes are in `DEVELOPMENT.md`. The change-detection belief of Stage IX was dropped
  (no measurable effect in Stage XI).
- Memory is the learner plus its shared comparison table, sampled every 15 episodes; temporary arrays
  during construction are not counted.
- `blank` cannot learn inside a probe, so its validity check is weak.
- That `s1`-`s3` were not read before the run rests on this session's word.
- `s1`, `s2`, `s3` and lifetimes 60001-60024 are now used.

## Audit status

**Not yet audited.** The protocol named a Fable agent. The owner stopped that agent before it wrote
anything and will arrange the audit separately, with a model from outside this session.
