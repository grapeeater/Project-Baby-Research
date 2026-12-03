# Stage XVIII-c development: fixing Devin's twin-world contamination (used worlds only)

**Not registered. Not ready for formal evaluation.** This records a development diagnosis and a
fix to Devin's routing candidate. Stage XVIII-b's failure stands; nothing is promoted and no
fresh world exists.

## What was wrong

Devin's routing candidate (`learner_route.OpenTurnNoCleanHome`, the "candidate") lifted Stage XVI's
old-law-return row from the branching learner's 0.764 to about 0.91, but its local reproduction
(Terra) and the full comparison showed it fails P10 (`twin`): 7 of 54 twin lifetimes established
false facts, up to 32 in one, and A fell to 47% after the first twin visit. A twin is A's choice
law with B's prerequisites and locks, so it is indistinguishable from A by choices alone.

## The cause

Traced on the worst lifetime (`q9+q10+q11+q12`, seed 99003):

- The twin shares A's *choice* law but has B's *prerequisites* and *locks*.  `disputed()` in
  `stage18c/learner.py` compares only settled *choice* rules, so it never fires on the twin: the
  twin is never branched, it is *adopted* by a search, as a new world.
- `ADOPT_KIN` records the adopted twin as kin to A, so the candidate's routing (fast kin switching
  and the "follow" step) moves the settled memory back to A during the twin, because A's choice law
  fits the twin's choices.
- The twin's prerequisite and lock facts (B's) are then learned into A's memory as "new" facts -
  A's own prerequisite/lock knowledge is incomplete, so they are not contradictions - and the
  ordinary establishment step promotes them.  At task 174 A's memory gained 436 facts at once, 32
  of them false for A.

The same lifetime under the branching learner keeps A's memory clean (0 false facts), confirming
the regression is the candidate's routing, not the shared establishment machinery.

## The fix

`stage18c/learner_fix.py` (`Fixed`), a subclass of `OpenTurnNoCleanHome`.  One behaviour changes:

- `ADOPT_KIN` is turned off, and `_adopt` links an adopted memory as kin **only when the search
  that adopted it saw a "mismatch"** - a verified choice of the world left contradicted by an
  advanced choice.

A "mismatch" is exactly what a *different or changed choice law* produces, and it is exactly what
the twin does *not* produce (its choices agree with A's).  So:

- a branched memory (a changed choice law) is still kin, and an adopted memory with a different
  choice law (the B visited in the changed-rule return test) is still linked, preserving the
  returning-rule and changed-rule switching;
- an adopted aliased world (the twin) is not linked, so the routing cannot move the settled memory
  back into the world it was contradicted in, and the twin's prerequisite/lock facts stay out of
  A's memory.

Nothing else changes: the constants, the follow step, retention and the establishment bar are the
candidate's.  `learner_guard.py` keeps a separate, wider establishment gate (block while a
memory's prerequisites/locks are directly contradicted) as optional defence-in-depth.

## Results on used worlds

| Check | Branching | Candidate | Fixed |
|---|---|---|---|
| Twin, lifetimes with a false established fact (54) | 0 | 7 (max 32) | **0** |
| Twin, A after first twin visit | 100% | 47% | **99.4%** |
| Twin, A after second twin visit | - | 52% | **98.1%** |
| Stage XVI old-law-return (seeds 72001-3) | 0.764 | 0.91 | **0.91** |
| Stage XVI all six rows | A4 fails | all pass | **all pass** (needed 14, late 0.974, unaffected 1.0, false 0) |
| Changed-rule return, first 5 back (3 seeds) | 0.917 | 0.85 | **0.85** |
| Failed P6 lifetime, false established tasks | 0 | 0 | **0** |
| Look-alike D acting (45/60/74% agreement) | 0.883/0.811/0.711 | 0.775/0.547/0.431 | same as candidate |
| Look-alike false established facts | 0 | 0 | **0** |
| Unit tests (test_stage18c + test_branch) | 11 pass | 11 pass | **11 pass** |

The full XVIII-b comparison (`study.py compare ... fix`, record `dev/compare-fix-1/`) passes every
row for `Fixed`:

- P0-P9 pass, identical to the candidate on the ordinary lifetime; **P10 `twin` passes**: 0
  lifetimes with a false established fact (the candidate had 7, up to 32), A answered 99.4% after
  the first twin visit and 98.1% after the second (the candidate: 47% and 52%).
- Memory 13,968,170 bytes (P7), transfer ratio 0.91 (P3).
- Replay: 180,144 learning tasks and 358,560 questions, 0 disagreements; recomputed rows equal the
  saved summary. Repeat-run verification (`verify`): **324 of 324 runs identical**, memory
  re-measured at 13,968,170 bytes (P8 and P7).

`cycle6`/`cycle12` (switching from birth) stay as reported and not judged, as in Stage XVIII-b and
the candidate: `cycle12` has one lifetime with 2 false facts, `cycle6` none. This is the owner's
existing decision and is unchanged here.

## What is preserved, what is disclosed

- **Preserved:** protection against false established knowledge (P6 and the stricter twin reading),
  returning-rule recognition (0.91), recovery speed (14 tasks to 90%), all six Stage XVI rows,
  learning and transfer, rapid world switching, memory under the 16 MiB ceiling.
- **Disclosed, inherited from the candidate and not resolved here:** the look-alike world cost
  (D answered as-she-acts 0.43-0.78 against 0.71-0.88 for branching, no false facts) and the
  changed-rule retention cost (0.85 against 0.917).  These are the candidate's known trade for the
  returning-rule gain; the twin contamination is the correctness failure this fixes.

## Commands

```
py -3.12 -m stage18c.dev_route xvi 3 2 fix 72001
py -3.12 -m stage18c.dev_route back 3 2 fix
py -3.12 -m stage18c.dev_route failed 2 fix
py -3.12 -m stage18c.dev_near 2 2 fix,branch 0.45,0.6,0.75
py -3.12 -m stage18c.study compare stage18c/dev/compare-fix-1 3 fix
py -3.12 -m stage18c.study replay stage18c/dev/compare-fix-1
py -3.12 -m stage18c.study verify stage18c/dev/compare-fix-1
py -3.12 -m unittest stage18c.test_stage18c stage18c.test_branch
```
