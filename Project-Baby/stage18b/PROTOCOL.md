# Stage XVIII-b registration: knowledge across worlds, with verified knowledge kept apart

Registered **before any fresh world exists**. The learner, tasks, measures and thresholds are frozen
by the commit that adds this file. Development: `DEVELOPMENT.md` and `PROPOSAL.md` (used worlds
only). Stage XVIII **failed** and stays failed, as does the handoff's original transfer target.

## Owner decisions this registration rests on (30 November 2026)

1. The four corrections (quoted in `PROPOSAL.md`).
2. "All four decisions approved, with one clarification. Accept the proposed contamination
   thresholds as provisional Adolescent requirements, but ensure Baby cannot pass memory protection
   tests merely by refusing to establish knowledge. Report actual learning, knowledge retained,
   task success and the consequences of incorrect hypotheses alongside contamination rates."
   And: "Proceed with registration and the fresh formal evaluation. Preserve all previous failures
   and disclosed limitations. Keep world generation bounded, preserve the frozen implementation and
   require at least eight genuinely distinct eligible worlds. If Stage XVIII-b passes, proceed to
   Stage XIX under its approved requirements. No promotion without independent audit and my
   approval. Keep everything local."
3. Asked how to register switching from birth, where she passes contamination only by establishing
   next to nothing (established knowledge alone answers 0% at 6-task and 13-22% at 12-task
   switching in development), the owner chose: **"Report it, don't pass it."** The P11 row proposed
   earlier is therefore not a row. It is recorded as an open weakness.

## Runs

**Lifetime** (as Stage XVIII): A, B, C, A again, then D, 120 learning tasks a visit, no label. D has
A's prerequisite and lock rules with X's choices. Arms: `new` (`learner.py`), `previous` (the Stage
XVIII learner), `wiped` (a new learner at every switch), `truth` (D only: given D's true
prerequisite and lock rules).

**Schedules** (`new` only), run for every set and seed:

- `protect`: A, B, C 120, 120, 120, then switching every 6, 12 and 3 tasks;
- `twin`: A 90, A's twin 60 (A's choices, B's prerequisites and locks), A 60, twin 60, A 30;
- `cycle6`, `cycle12`: switching every 6 or 12 tasks from birth, 96 tasks per world.

**Examinations.** 20 unseen 3-5 target questions, persistent context (strict also reported).
**Established-only** examinations answer a separate set of 20 per world with a copy that holds only
the established part of every memory: after visits 0 and 2 of the lifetime, and wherever a schedule
is examined and at its end.

**Established** and **unverified** are as `learner.py` states. A fact is **false** if no visited
world accounts for it, memory by memory.

## Rows

Pooled over all lifetimes. **Provisional Adolescent requirements:** the thresholds of P6, P9 and
P10.

| Row | Requirement |
|---|---|
| P0 | at least 8 usable sets with 8 different A worlds |
| P1 | A's questions on return, before practice: at least 90%, and at most 5 points below the score when A was left |
| P2 | first 10 learning tasks back in A: at least 90% |
| P3 | transfer: below |
| P4 | A's own memory (the one most used in visit 0, picked by the examiner), second set of 20 A questions: after B and C at most 3 points below the score when A was left |
| P5 | actions taken from another world's memory, a visit's first 5 tasks not counted: under 2% |
| P6 | no false established fact after any task of the lifetime; **and** established knowledge alone answers at least 90% for A after visit 0, and for A, B and C after visit 2 |
| P7 | learned memory under 16,000,000 bytes in every run of `new` |
| P8 | every run of `new` repeats identically (`verify`) |
| P9 | `protect`: no false established fact after any task; at the end A, B and C each at least 90%, as she acts **and** from established knowledge alone |
| P10 | `twin`: false established knowledge in at most 1 lifetime in 16; after each twin visit A at least 90% as she acts; and A at least 90% from established knowledge alone after visits 0, 2 and 4 |

**The stage passes only if every row passes and the replay and verification agree.**

### P3, exact calculation (`measure.py`)

1. A lifetime's score: share of D's 20 questions solved, averaged over D tasks 1 to 30.
2. Gain = score minus the score of the learner new to D (same D world, seed and questions).
3. Average over seeds within each D world. The D world is the unit.
4. Mean over D worlds with a two-sided 95% Student-t interval.
5. Passes only if there are at least 8 D worlds, the ceiling's lower bound is above zero, her lower
   bound is above zero, and 5 x her mean gain >= 4 x the ceiling's.

The Stage XVIII measure (tasks to 90% on pooled curves) is not computed for a verdict.

## Always reported, whatever the verdict

For the lifetime and each schedule, `cycle6` and `cycle12` included: lifetimes with false
established knowledge and the most facts; established and held facts at the end; established-only
and as-she-acts examination shares; task success; share of tasks with a false unverified assumption,
success and failed actions with and without one, and failed or needless actions explained by one.

## Fresh worlds

Twelve authors, one world each, `q1`-`q12`, from `AUTHOR_BRIEF.md`. The implementation session does
not read them before the run. Eligibility is `eligibility.py`: rules alone, new against every used
world, and no fresh world 70% or more alike an earlier fresh one in prerequisite or lock pairs.
There is one set per eligible world A, in name order: B, C and X are the next eligible worlds
around the circle, skipping any whose choice rule agrees on half or more of the choices with one
already in the set. (Changed from rotations before registration: a dry run showed that one alike
pair could remove several rotations and stop the run.) Seeds from 99001: as many as give at least 48 lifetimes, never fewer than 6.
All usable sets run on all those seeds.

**Bound on generation:** twelve authors; if fewer than 8 usable sets result, **one** round of at most
four replacements, each told only pass or fail per requirement. If still fewer than 8: stop and
report. No world is added or replaced for any other reason, and none after any run.

## Fallbacks

| | Condition | What happens |
|---|---|---|
| F1 | fewer than 8 usable sets after the replacement round | no run |
| F2 | ceiling's lower bound not above zero | P3 is not passed; no other measure takes its place |
| F3 | run interrupted before a summary is saved | delete the partial `results/`, rerun the identical commit, record it |
| F4 | code defect found after fresh worlds exist | nothing is judged from them; fix on used worlds, register again, new worlds |
| F5 | replay or verification disagrees | not passed |
| F6 | any row fails | not passed; Stage XIX is not started |

## Known weaknesses, disclosed before the run

- Switching from birth: little or nothing becomes established; she acts on assumptions that are often
  false; task success is lower than the Stage XVIII learner's (about 80% against 89% at 12 tasks).
- A twin is indistinguishable until something contradicts her; some twin lifetimes establish a few of
  its facts, and the twin world itself is only partly learned.
- Unfamiliar rule shapes are not tested here.
- The identification, establishment rules and their constants are written, not learned, and tuned on
  used worlds. About twenty variants were tried.
- Stage XVI on used worlds: all rows pass; first-try success when an old law returns 91.7% (Stage
  XVIII learner 93.1%).

## Feasibility on used worlds, with the registered code

`dev/rehearsal-2`, 44 lifetimes over 12 used sets: every row above passes. Established knowledge
alone answers 98.9-100% (lifetime), 99-100% (`protect`) and at least 98% for A (`twin`). The twin
had false established knowledge in 1 of 44. Her transfer gain 12.8 points (95% from 6.5), the
ceiling's 13.7 (from 7.1). Replay: 0 disagreements, figures equal; 220 runs repeated identically.

Two faults found while registering and fixed before this commit: the earlier proposal said 1
lifetime in 16 for the twin while its code checked 1 in 8; and one reported count of consequences
depended on Python's set ordering. A test now pins the twin threshold.

## Commands

    py -3.12 -m stage18b.eligibility record
    py -3.12 -m stage18b.study final
    py -3.12 -m stage18b.study replay stage18b/results
    py -3.12 -m stage18b.study verify stage18b/results
