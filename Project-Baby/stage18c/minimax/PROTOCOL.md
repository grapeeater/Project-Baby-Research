# Stage XVIII-c registration: knowledge across worlds, with identity-gated establishment

**Draft for the owner's approval.  Nothing is registered yet.**  No fresh world exists, no run
has been started, and no result is claimed.  The learner, the tasks, the measures and the
thresholds below are to be frozen by the registration commit, before any fresh world is written.

Stage XVIII **failed** (transfer row) and Stage XVIII-b **failed** (P6: one false established
fact in 1 of 54 lifetimes).  Both failures stand and are not re-judged.  Graduation requirements
are unchanged.

## Owner decisions this registration rests on (30 November 2026)

1. "Distinguish temporary hypotheses from verified knowledge. Report incorrect assumptions and
   their consequences separately. Do not allow unverified information to become established
   knowledge without sufficient evidence."
2. "Keep knowledge transfer as an Adolescent requirement. Correct the unreliable statistical
   measurement, justify the replacement independently of whether Baby passes, and require at
   least eight genuinely distinct eligible worlds. Preserve all previous failures and document
   the amendment."
3. "Address both rapid-switching corruption and twin-world contamination. When environments
   cannot yet be distinguished, Baby must preserve uncertainty and protect existing knowledge
   rather than confidently merge incompatible information."
4. "Replace the duplicate examination row and correct the incomplete replay verification."

## The change from Stage XVIII-b

One rule, in the learner, at the boundary where unverified tasks become established knowledge:

> A task may enter the established part of a memory only while the memory's world is identified.

Concretely, for a mature memory (established knowledge exists to protect):

* a task whose choices contradict the memory's established choices is not established; and
* while the working view holds a choice law that contradicts the memory's established choices,
  nothing new is established in that memory.

A changed rule inside one world and a different world that shares the prerequisites are not the
same thing, and the choice laws alone cannot tell them apart.  The learner therefore does not
pretend to know: the facts stay hypotheses in the working view, she keeps acting on them, they
are reported as assumptions with their consequences, and they are never called knowledge.  The
memory's established part is left exactly as it was.

A young memory bootstraps exactly as Stage XVIII-b's did, so first learning is unchanged.

Everything else is Stage XVIII-b's: the actions, the memories, the lending of established
knowledge to a new world, the planning, the tasks and every measure.  `stage18b/learner.py`,
`stage18b/run.py`, `stage18b/measure.py`, `stage18b/facts.py` and `stage18b/results/` are
untouched.

## Runs

**Lifetime** (as Stage XVIII-b): A, B, C, A again, then D, 120 learning tasks a visit, no
label.  D has A's prerequisites and locks with another world's choices.  Arms: `new` (the
Stage XVIII-c learner), `previous` (the Stage XVIII-b learner), `wiped` (a new learner at every
switch), `truth` (D only: given D's true prerequisite and lock rules).

**Schedules** (`new` only), every set and seed:

* `protect`: A, B, C 120, 120, 120, then switching every 6, 12 and 3 tasks;
* `twin`: A 90, A's twin 60 (A's choices, B's prerequisites and locks), A 60, twin 60, A 30;
* `cycle6`, `cycle12`: switching every 6 or 12 tasks from birth, 96 tasks per world.

**Examinations.** 20 unseen 3-5 target questions, persistent context (strict also reported).
**Established-only** examinations answer a separate set of 20 per world with a copy that holds
only the established part of every memory: after visits 0 and 2 of the lifetime, and wherever a
schedule is examined and at its end.

**Established** and **unverified** are as `stage18b/learner.py` states them.  A fact is **false**
if no visited world accounts for it, memory by memory.

## Rows

Pooled over all lifetimes.  Every Stage XVIII-b row is carried over unchanged; two rows are
added, both of which make the pass harder, not easier.

| Row | Requirement | Stage XVIII-b |
|---|---|---|
| P0 | at least 8 usable sets with 8 different A worlds | same |
| P1 | A's questions on return, before practice: at least 90%, drop at most 5 | same |
| P2 | first 10 tasks back in A: at least 90% | same |
| P3 | transfer: her lower bound above zero and at least 80% of the ceiling's | same (repaired measure) |
| P4 | A's own memory (the one most used in visit 0, picked by the examiner), second set of 20 A questions: drop at most 3 | same |
| P5 | actions taken from another world's memory, a visit's first 5 tasks not counted: under 2% | same |
| P6 | no false established fact after any task of the lifetime; established knowledge alone answers at least 90% for A after visit 0, and for A, B and C after visit 2 | same |
| **P6a** | **for every memory and every visited world: the world's rules account for every established fact of that memory** | **new** |
| **P6b** | **D is learned, not merely avoided: the established part of D's own memory answers D's questions at least 90% at the end of the D visit** | **new** |
| P7 | learned memory under 16,000,000 bytes in every run | same |
| P8 | every run repeats identically | same |
| P9 | `protect`: no false established fact after any task; at the end A, B and C each at least 90%, as she acts and from established knowledge alone | same |
| P10 | `twin`: false established knowledge in at most 1 lifetime in 16; A at least 90% after each twin visit | same |

P6a is P6's first half, checked per memory rather than as a pooled count, so that one clean
memory cannot cover for another.  P6b prevents the fix from being passed by establishing
nothing: the world that the protocol builds for transfer must still be learned.

### P3, exact calculation (`stage18b/measure.py`)

Unchanged from Stage XVIII-b: a lifetime's score is the share of D's questions solved, averaged
over D tasks 1 to 30; the gain is that score minus the score of a learner new to D on the same
world, seed and questions; seeds are averaged within each D world; the D world is the unit; the
mean has a two-sided 95% Student-t interval.  P3 passes only if there are at least 8 D worlds,
the ceiling's lower bound is above zero, her lower bound is above zero, and 5 x her mean gain >=
4 x the ceiling's.

### Always reported, whatever the verdict

For the lifetime and each schedule, `cycle6` and `cycle12` included: lifetimes with false
established knowledge and the most facts; established and held facts at the end; established-only
and as-she-acts examination shares; task success; the share of tasks with a false unverified
assumption; success and failed actions with and without one; and failed or needless actions
explained by one.

## Fresh worlds

Twelve authors, one world each, `r1`-`r12`, from `AUTHOR_BRIEF.md`.  The implementation
session does not read them before the run.

`q1`-`q12` are now **used** worlds: Stage XVIII-b ran them formally.  They count towards "new
against every used world" and are never eligible again.  The fresh seeds are 99101-99112, so no
seed is shared with an earlier formal run.

**Eligibility** (`eligibility.py`): rules alone.  The interface (as Stage XVIII-b); the
prerequisite, choice and lock rules expressible; the world supports the lock tasks (long
chains and traps reported separately); new against every used world, including Stage XVIII-b's
fresh worlds; and, in name order, a fresh world whose prerequisite pairs or lock pairs overlap
an already accepted one by 70% or more is not used.

**Sets**: one for each eligible world A, in name order.  B, C and X are the next eligible worlds
around the circle, skipping any whose choice rule agrees on half or more of the choices, on any
seed, with one already in the set; X is also skipped if D (A's prerequisites and locks with X's
choices) fails the interface check.  At least 8 sets are needed.

**Bound on generation**: twelve authors; if fewer than 8 usable sets result, one round of at most
four replacements, each told only pass or fail per requirement.  If still fewer than 8: stop and
report.  No world is added or replaced for any other reason, and none after any run.

## What the development showed (used worlds only)

- The lifetime that failed Stage XVIII-b's P6 (`q7+q8+q9+q10`, seed 99006): **0 of 600 tasks
  with a false established fact**, against 27 before; D's success 101/120, unchanged; A's
  established law unchanged.
- Stage XVI adaptation: identical to Stage XVIII-b's learner on all six rows.
- Single world: the established rules are identical, byte for byte.
- The full rehearsal over the nine used sets with all four schedules: `dev/check-all-*.json`.

## Commands

    py -3.12 -m stage18c.eligibility check r1        # what an author may run
    py -3.12 -m stage18c.eligibility record          # all fresh worlds; writes eligibility.json
    py -3.12 -m stage18c.study final                 # once, after the worlds are frozen
    py -3.12 -m stage18c.study replay stage18c/results
    py -3.12 -m stage18c.study verify stage18c/results

## Fallbacks

| | Condition | What happens |
|---|---|---|
| F1 | fewer than 8 usable sets after the replacement round | no run |
| F2 | the ceiling's lower bound is not above zero | P3 is not passed; no other measure takes its place |
| F3 | the run is interrupted before a summary is saved | delete the partial `results/`, rerun the identical commit, record it |
| F4 | a code defect is found after fresh worlds exist | nothing is judged from them; fix on used worlds, register again, new worlds |
| F5 | replay or verification disagrees | not passed |
| F6 | any row fails | not passed; Stage XIX is not started |

## Known weaknesses, disclosed before the run

- Switching from birth: little or nothing becomes established; she acts on assumptions that are
  often false.  This is reported, not judged, as in Stage XVIII-b.
- A twin is indistinguishable until something contradicts her; some twin lifetimes establish a
  few of its facts.
- Unfamiliar rule shapes are not tested.
- The establishment and identification rules and their constants are written, not learned, and
  tuned on used worlds.
- The identity rule is conservative: when a rule changes inside one world and the change cannot
  be told from another world, the new law stays a hypothesis.  That is the intended behaviour,
  and it costs established knowledge in that case; it is reported.

## Not started

Stage XIX is not started and no promotion is requested.  The owner approves this registration
before any fresh world is written.
