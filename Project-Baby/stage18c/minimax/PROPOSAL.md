# Stage XVIII-c proposal: identity-gated establishment (awaiting the owner's approval)

30 November 2026.  **Nothing here is registered.  No fresh world exists.**  Everything below was
developed and measured on worlds that earlier stages had already used.  Stage XIX is not started
and no promotion is requested.

## What stands unchanged

- Stage XVIII **failed** (transfer row; her saving's lower bound was exactly zero).  Stage XVIII-b
  **failed** (P6: one false established fact in 1 of 54 lifetimes).  Neither is re-judged here.
- The Stage XVIII-b code, record, worlds and results are untouched.
- The audit of Stage XVIII is committed as written (`stage18/audit/`).
- Graduation requirements are unchanged.

## The owner's decisions this proposal rests on (30 November 2026, verbatim)

1. "Distinguish temporary hypotheses from verified knowledge. Report incorrect assumptions and
   their consequences separately. Do not allow unverified information to become established
   knowledge without sufficient evidence."
2. "Keep knowledge transfer as an Adolescent requirement. Correct the unreliable statistical
   measurement, justify the replacement independently of whether Baby passes, and require at least
   eight genuinely distinct eligible worlds. Preserve all previous failures and document the
   amendment."
3. "Address both rapid-switching corruption and twin-world contamination. When environments cannot
   yet be distinguished, Baby must preserve uncertainty and protect existing knowledge rather than
   confidently merge incompatible information."
4. "Replace the duplicate examination row and correct the incomplete replay verification."

## 1. The diagnosis

Stage XVIII-b's P6 failure was not noise and not a measurement error.  A fact of world D became
established knowledge in A's memory.  `stage18c/trace_p6.py` shows the whole path on the
failing lifetime:

- D shares A's prerequisites and locks, so it looks like A with a changed rule.  The learner
  stayed in A's memory for 117 of 120 tasks in D and opened a second law there.
- A task counts as "clean" when the choices it shows are held by the union of the established
  rules and the working view's rules.  The working hypothesis certified itself: D's choice looked
  "held" because the view held it.
- The hindsight map used the same union, so later D tasks bore out earlier D tasks.
- `two_worlds` needs sixteen comparable choices before it can call two laws two worlds.  With four
  rules it could not judge, and the mixed candidate was accepted.

The false fact was `('c', 1, 0, 0, 3, 0, 2)`: true in D, false in A.

## 2. The fix (`stage18c/learner.py`)

One rule, at the boundary where unverified tasks become established knowledge:

> A task may enter the established part of a memory only while the memory's world is identified.

When a candidate would give the established part a second choice law, the two laws must be
positively identified as one world's before the candidate is promoted: at least
`IDENTITY_MIN = 16` comparable choices, and at least `SAME_WORLD = 0.5` of them agreeing.
Those thresholds are the ones Stage XVIII already wrote down: a changed law keeps half its
choices or more, another world keeps about a quarter (`stage18/learner.py`).  Below sixteen
comparable choices, or between the two, the question cannot be answered, and the learner does not
answer it:

- the facts stay hypotheses in the working view;
- she keeps acting on them;
- they are counted and reported as incorrect assumptions with their consequences;
- they are never called knowledge;
- the memory's established part is left exactly as it was.

Refused tasks stay in the pending list, so the evidence survives and the question can be settled
later with more observations.

Nothing else changes: the choices she makes, the memories she makes, the knowledge she lends to a
new world, and the way she plans are all Stage XVIII-b's.

## 3. What was measured (used worlds only)

| Check | Stage XVIII-b | Stage XVIII-c |
|---|---|---|
| The failing lifetime: false established facts | 1 lifetime of 54, 27 tasks | **0 tasks of 600** |
| The same lifetime: D's task success | 101/120 | 101/120 |
| The same lifetime: A's established law | 124 rules | 124 rules, unchanged |
| Stage XVI adaptation, six rows | all pass | **identical** (0.833 / 14 / 0.993 / 0.854 / 1.0 / 0) |
| A changed law taken for a new world | 2 of 16 | 2 of 16 |
| Single world, 60 tasks | established rules R | established rules R, byte for byte |

The full run over the nine used sets with all four schedules is in `stage18c/dev/`; the numbers
are in `stage18c/DEVELOPMENT.md`.

## 4. Rows for the next formal evaluation

The rows are Stage XVIII-b's, unchanged, plus one row for what was fixed.

| Row | Requirement |
|---|---|
| P0 | at least 8 usable sets, 8 different A worlds |
| P1 | A on return, before practice: at least 90%, drop at most 5 |
| P2 | first 10 tasks back in A: at least 90% |
| P3 | transfer: her lower bound above zero and at least 80% of the ceiling's (Stage XVIII-b's repaired rule, unchanged) |
| P4 | A's own memory, second set of 20 A questions: drop at most 3 |
| P5 | actions taken from another world's memory, a visit's first 5 tasks not counted: under 2% |
| **P6** | **no false established fact after any task of the lifetime; established knowledge alone answers at least 90% for A after visit 0 and for A, B and C after visit 2** |
| **P6a** | **no fact of one world established in a memory of another world: for every memory, every visited world's rules account for every established fact of that memory** |
| **P6b** | **D is learned, not merely avoided: the established part of D's own memory answers D's questions at least 90% at the end of the D visit** |
| P7 | learned memory under 16,000,000 bytes in every run |
| P8 | every run repeats identically |
| P9 | `protect`: no false established fact after any task; at the end A, B and C each at least 90%, as she acts and from established knowledge alone |
| P10 | `twin`: false established knowledge in at most 1 lifetime in 16; A at least 90% after each twin visit |

P6a and P6b are additions, not relaxations.  P6a says the same thing as P6 in a form that can be
checked per memory rather than only through the pooled count; P6b prevents the fix from being
passed by establishing nothing.  Every row that Stage XVIII-b registered is carried over
unchanged.

## 5. Development results the fix must reproduce

- The failing lifetime itself: zero false established facts, D's success unchanged at 101/120.
- Stage XVI adaptation: all six rows identical to Stage XVIII-b's learner.
- Single world: the established rules identical, byte for byte.
- The rehearsal over the nine used sets: every Stage XVIII-b row passes with the Stage XVIII-c
  learner, and P6a and P6b pass too.

## 6. Fresh worlds for the next formal evaluation

The next formal evaluation needs worlds that have never been used.  `q1`-`q12` are now used
worlds: they were Stage XVIII-b's fresh set, and they are development material from here on.
The author brief, eligibility check and set rule are Stage XVIII-b's, unchanged, applied to a new
series (`r1`-`r12`) written by authors who have not seen the learner or the results.

The bound on generation is unchanged: twelve authors, one world each; a replacement round of at
most four, each told only pass or fail per requirement; no world added or replaced for any other
reason, and none after any run.

## 7. Fresh worlds and the owner's approval

This document is for the owner.  The next formal evaluation is registered only after the owner
approves it.  Until then:

- no world is written;
- no run is started;
- the learner is not frozen;
- no result is claimed.

## 8. Commands

    py -3.12 -m stage18c.dev lifetime 99006 q7+q8+q9+q10
    py -3.12 -m stage18c.dev_preserve change 1
    py -3.12 -m unittest stage18c.test_stage18c
