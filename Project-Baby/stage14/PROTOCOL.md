# Stage XIV protocol: Child, behaviour correction

Committed after verification on **previously used data only**, and **before any fresh environment was
written or any final run**.

## The change

The Stage XIII audit found that a merely believed prerequisite (weighted share 0.97 or more) was
completed first, so the action that would disprove it never happened. Now, while learning, only a
**proven** prerequisite is completed first. A believed one is challenged by trying the target with it
still open, when the choice is likely enough to be informative; after one failed attempt in an
episode she follows her beliefs again. No probability level counts as proof. Explanations, memory and
contexts are Stage XIII's.

Second change: "confident" now requires every surviving explanation to agree on every pair, as Stage
XIII's protocol said; its code used a weighted share.

## Verification on used data

`alpha` 80010 and 80012 and `f6` 80001 and 80002: probes 24, 25, 33, 31 of 40 before; 40 of 40 after,
with no wrong beliefs left. Eleven other reachable cases unchanged at 40 of 40. **Cost:** on worlds
outside her language, `f2` fell from 40 to 22 and `f5` from 39 to 36: over-broad beliefs that happened
to help are now disproved, and she then says she is not confident. No false stored knowledge.

## Requirements

**H1-H9 exactly as in `stage13/PROTOCOL.md`**, with the same intervals, budgets, conditions, probes
and reachability checker, applied to new environments and seeds:

- Fresh families `g1`-`g8`, written by four separate agents who see only `stage11/env.py`. They are
  asked that at least one of each pair not order targets by the total of their attributes, because
  that form dominated earlier authors' work. Not read or run before the freeze.
- Familiar: `alpha`, `beta`, `toddler`. Reported, not graded: `s2`.
- Final lifetimes 90001-90012, run **once**. Development 71001-71012 on used families only.
- Arms as Stage XIII (`previous` is the Stage XII learner), plus `unchanged` (the Stage XIII learner,
  fresh and familiar families, `stable`), reported and not gated, to show what the change does.

## Reporting

Report every gate, per-family results including `s2`, how new each fresh rule really is, and
limitations. Then independent audit by Fable, arranged by the owner. **No promotion without the
owner's approval.** No remote changes.
