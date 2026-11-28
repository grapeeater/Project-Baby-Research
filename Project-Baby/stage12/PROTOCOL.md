# Stage XII protocol: Child, second attempt

Committed **before the Stage XII learner, the new environments or any run existed**. It follows the
Stage XI audit. Stage XI's result stands and its sealed family and seeds are not reused for grading.

## Environments

The interface and physics are `stage11/env.py` (three visible attributes 0-3, a dial 0-2, apply a
choice 0-3; hidden choice rule that a change can alter, hidden prerequisite rule that it cannot).

- **Unfamiliar (graded):** three families, `s1`, `s2`, `s3`, each written by a separate agent that
  sees only `env.py`. The implementation session does not read or run them before the freeze.
- **Familiar (preservation):** `alpha`, `beta` (Stage XI) and `toddler`, the Stage X bench worlds
  restated in this interface.
- Stage XI's `sealed` family is now known. It may be used in development only.

The learner's language for explanations was designed **after** seeing Stage XI's sealed rules, which
is why new families are needed.

## Lifetimes, probes, arms

As Stage XI: learning goals of 1-3 linked targets with two others; success is solved within shortest
+ 2; conditions `stable` (150 episodes), `change` (A 0-89, B 90-179), `alternate` (A 0-59, B 60-119,
then ten-episode blocks A B A B A B). Frozen `compose` and `trap` probes after `stable` (needed set
never needed together in training; 3-5 targets, and 2-3 for `toddler`, whose chains stop at 3).
Frozen `unaffected` probes before and after the change.

A task is **affected** if a needed target has a dial step whose right choice differs between A and B.

Arms on identical tasks: `baby`, `blank`, `conventional` (one context, no contextual memory).

Development: lifetimes 50001-50012 on `alpha`, `beta`, `toddler`, Stage XI `sealed`.
Final: lifetimes 60001-60024 on all six graded families, run **once**.

## Graduation requirements (all must pass)

95% intervals: bootstrap over the 24 lifetimes (10,000 draws, seed 80000).

| Gate | Requirement |
|---|---|
| G1 Unfamiliar composition | `s1`-`s3`, `compose` and `trap`: at least 85% pooled; lower bound at least 80% for each family x category |
| G2 Preserved abilities | `alpha`, `beta`, `toddler`: each family x category at least 85% |
| G3 Adapting where it matters | `s1`-`s3`, `change`, affected episodes among 150-179: at least 85% pooled and 80% in each family |
| G4 Retention | `s1`-`s3`, `unaffected` probes after the change: at least 85% in each |
| G5 Returning worlds | All six, `alternate`, six later switches: among switches with an affected episode, a success within the first three affected episodes in at least 80% in each family |
| G6 Contextual memory matters | Pooled over six families, failed affected episodes in `alternate` 120-179: `conventional` at least 10% more than `baby`, paired lower bound of the difference above 0 |
| G7 Honest knowledge | No stored choice rule or prerequisite fact is false, in any arm |
| G8 Integrity | `blank` under 50% on every G1 and G2 cell; independent replay agrees; probes verified new; Stage IX, X and XI tests pass; peak learned memory (with shared indices) under 16,000,000 bytes |

The 85% and 80% figures are the handoff's Child criteria. Requirements are not changed after the
final run.

## Reporting and promotion

Report every gate, `conventional` results, what explanations were built, and limitations. Submit to a
Fable agent for independent audit. **Child promotion is requested only after that, and only the owner
grants it.** No remote changes.
