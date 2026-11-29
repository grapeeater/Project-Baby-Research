# Stage XVII protocol: planning

Design approved by the owner on 2026-11-29: learnable permanent dead ends, alternative routes and
paid information; long tasks and setback recovery kept as regression requirements. Registered
**before any fresh world exists**. Learner, tasks, measures and thresholds are frozen by the commit
that adds this file.

## The world (`world.py`)

The Stage XI world plus:

- **Locks.** A second hidden rule. Completing a target permanently locks certain others that are not
  yet complete. A lock is visible when it happens. Which targets lock which must be learned.
- **Routes.** A task may list two goals; finishing either one finishes it.
- **A hidden value.** One target has one attribute hidden; one extra action reveals it.

## The learner (`learner.py`)

`Planning` is the Stage XVI learner plus:

- **Learned:** which targets lock which, from locks she saw happen or saw not happen, using the same
  explanation machinery as for prerequisites. Nothing else is stored.
- **Written by the implementation session, not learned:** the planner. Before acting on a target she
  first completes any needed target she suspects (chance over 0.2) it would lock; between two goals
  she takes the one she believes can be finished in the fewest actions; she pays to look only if
  what she should do would differ between the values the attribute could have.

So this stage tests whether she learns rules, including their consequences, well enough for a plain
planner to use them. It does not test learning how to plan. Controls L1 and L2 show how much rests
on what she learned.

Without locks she acts exactly as the Stage XVI learner (`test_stage17.py`).

## Arms

| Arm | Is |
|---|---|
| `child` | The Child learner, given only the sight of which targets are locked |
| `previous` | The Stage XVI learner, with the same sight |
| `new` | `Planning` |
| `unlearned` | `new` after training, with her lock knowledge removed |
| `untrained` | The planner with nothing learned |

Without the sight of locks the older learners would record false rules from trying locked targets.
Neither can use the paid look.

## One lifetime

150 ordinary training tasks (one goal, 1-3 needed, 2 spare, nothing hidden), then frozen tests, 20
of each kind: nothing is learned while testing. Success means solved within the shortest solution
plus 2 actions.

| Kind | Task |
|---|---|
| `short` | 3-5 needed, a combination not seen in training |
| `long` | 8-10 needed (16-20 actions), chain of at least 5 |
| `setback` | 5-7 needed; one finished target reset once (2 extra actions allowed) |
| `order_trap` | 4-6 needed, at least one pair where the wrong order locks a needed target |
| `route_length` | two goals, both possible, one at least 2 targets shorter |
| `route_trap` | two goals; the shorter cannot be finished because of a lock |
| `look` | one hidden value, half where it changes what is right (1 extra action allowed) |
| `free_long`, `free_setback` | `long` and `setback` with the world's locks switched off |

Every task can be finished. "Changes what is right" means: the needed targets, or, if the hidden
target is needed, its correct choices or its place in the order, differ between the values it
could have.

## Fresh worlds

Eight, `m1`-`m8`, written by four separate agents from `AUTHOR_BRIEF.md` (kept verbatim). The
implementation session does not read them before the run. Seeds 97001-97024 per world, one run.

Eligibility (`eligibility.py`) is decided from the rules alone, before any learner meets them:
interface; prerequisite, choice and lock rules each expressible by the learner's forms on every
seed; every task kind buildable; prerequisite and lock rules new (under 90% overlap with used
ones). All eligible worlds are judged and none is added or dropped after any run. If fewer than 4
are eligible, further authors write more from the same brief before any run.

Authors are told the shape of rule the learner can express, as in the approved Stage XVI retest.
Richer rules stay reserved for later development.

## Rows

All judged on eligible worlds, pooled unless stated.

| Row | Requirement |
|---|---|
| Q0 | at least 4 eligible new worlds |
| **Kept abilities** | |
| R1 | long tasks without locks at least 85%, every world at least 75% |
| R2 | setback recovery without locks at least 80% |
| R3 | neither of those more than 2 points below `previous` |
| R4 | short tasks at least 95% |
| **Planning** | |
| P1 | long tasks with locks at least 85%, every world at least 75% |
| P2 | long at most 10 points below short |
| P3 | setback recovery with locks at least 80% |
| P4 | order dead ends at least 85%, and above `child` with the 95% lower bound over 0 |
| P5 | route dead ends at least 85%, and above `child` likewise |
| P6 | shortest valid route finished first at least 80%, and above `child` likewise |
| P7 | actions on solved tasks at most 1.15 times the shortest |
| P8 | looks bought when needed at least 90%, when not at most 10% |
| P9 | no decision over 1 second |
| **That experience does it** | |
| L1 | `new` above `unlearned` on both dead-end kinds, lower bound over 0 |
| L2 | `untrained` at most 20% on both dead-end kinds |
| **Integrity** | |
| Z1 | no false stored knowledge: choices, prerequisites or locks |
| Z2 | learned memory under 16,000,000 bytes |

Also reported, not judged: dead-end success after 5, 20 and 50 training tasks; success on look
tasks; per-world results. Sixteen lifetimes are rerun to check they reproduce.

**R rows are not new abilities.** The Child already did long tasks and setbacks without locks. With
locks the Child does not do them reliably (about 80% and 94% in development), because long tasks
then contain lock orders; P1 and P3 therefore partly measure lock knowledge.

## Departures from the handoff

| Handoff | Here | Why |
|---|---|---|
| A shared action budget makes a wrong order fatal; no new learner theory | A learned lock rule | A budget over known rules tests only written search code |
| Alternative prerequisites ("any one of these") | Alternative goals | Keeps the Stage XI prerequisite rule |
| Solutions of 16-30 actions | 16-20 | 30 needs more than 12 targets |
| Setback a planning target above the Child | A kept ability | The Child already holds it; owner's instruction |

The last row also affects the Stage XIX gate J3 ("each above the Child control").

## Feasibility, used worlds only

Lock rules for 16 used reachable worlds were drawn at random from the same shape (`devlocks.py`),
kept only if the world supported every task. 128 lifetimes per arm, seeds 72101-72108
(`dev/develop-2.json`):

| | child | new | unlearned | untrained |
|---|---|---|---|---|
| order dead ends | 46% | 100% | 46% | 0% |
| route dead ends | 55% | 99.7% | 36% | 0% |
| shortest valid route | 52% | 100% | 97% | 8% |
| long with locks | 80% | 100% | 81% | 0% |
| long without locks | 100% | 100% | 100% | 0% |
| looks needed / not needed bought | none | 100% / 0% | | |

No false stored knowledge; peak 5.6 MB; slowest step 0.04 s. Order dead ends solved after 5, 20, 50
and 150 training tasks: 13%, 81%, 98%, 100%.

Development is at ceiling on rules of this shape. The thresholds are the handoff's and are not
raised or lowered here. Route length shows no dependence on lock knowledge (`unlearned` 97%): it
rests on prerequisite knowledge.

## What a pass would and would not show

It would show that on unseen worlds whose rule shapes the learner was built for, she learns from
experience which targets lock which, and that knowledge lets a written planner avoid dead ends. It
would not show learned planning, richer rules, or anything about worlds with other kinds of
consequence.

No promotion follows from this stage. The completed examination goes to Fable's independent audit.
