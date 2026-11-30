# Stage XVIII protocol: knowledge across worlds

Registered **before any fresh world exists**. Learner, tasks, measures and thresholds are frozen by
the commit that adds this file. Development: `DEVELOPMENT.md` (used worlds only).

## Owner decisions this protocol rests on

1. 29 November 2026, examinations: persistent context, strict also reported (`CLARIFICATION.md`).
2. 29 November 2026, transfer, in the owner's words: "Option 1 approved. Replace the transfer target
   with the proposed requirement to achieve at least 80% of the savings demonstrated by the learner
   supplied with the true transferable rules, while still demonstrating a statistically reliable
   improvement over a fresh learner. Define the exact calculation, confidence requirements and
   fallback conditions before registration. Preserve and report the original target and its failure
   alongside the revised results."

## The lifetime (`run.py`)

Worlds A, B, C, A again, then D, with no label; 120 learning tasks a visit. D has A's prerequisite
and lock rules and a choice rule of its own (X's). Every world has a lock rule. An examination is 20
unseen 3-5 target questions, answered by frozen copies; success is solved within the shortest
solution plus 2 actions. A's questions are asked when A is left, after B and C, and on returning
before any practice. D's are asked after 0 to 30 learning tasks in D.

| Arm | Is |
|---|---|
| `new` | the Stage XVIII learner (`learner.py`) |
| `previous` | the Stage XVII learner, one memory |
| `wiped` | a new learner at every world switch; its D curve is the learner new to D |
| `truth` | D only: the Stage XVII learner handed D's true prerequisite and lock rule for every pair of targets, and nothing about choices |

## Fresh worlds and lifetimes

Eight worlds, `p1`-`p8`, written by four separate agents from `AUTHOR_BRIEF.md` (kept verbatim).
The implementation session does not read them before the run. Eligibility (`eligibility.py`) is
decided from the rules alone before any learner meets them: interface; prerequisite, choice and lock
rules expressible by the learner's forms; the lock tasks can be built; prerequisite and lock rules
new (under 90% overlap with used ones). Lifetime sets are taken in name order around the circle of
eligible worlds, A, B, C, X; a set is rejected if two of its choice rules agree on half or more of
the choices on any seed. Seeds start at 98001: as many as give at least 48 lifetimes, never fewer
than 6. All usable sets are run on all those seeds; none is added or dropped after any run.

## Rows

| Row | Requirement | Judged on |
|---|---|---|
| P0 | at least 4 usable sets | eligibility |
| P1 | A's questions on return, before practice: at least 90%, and at most 5 points below the score when A was left | `new`, persistent context, pooled |
| P2 | first 10 learning tasks back in A: at least 90% | `new`, pooled |
| P3 | transfer to D, revised: below | `new`, `wiped`, `truth` |
| P4 | A's questions after B and C: at most 3 points below the score when A was left | `new`, persistent context |
| P5 | actions taken from a memory belonging to another world, not counting a visit's first 5 tasks: under 2% | `new` |
| P6 | no false stored knowledge: none in kept memory after any learning task, and none anywhere, working notes included, at the end of any visit | `new` |
| P7 | learned memory, all worlds together, under 16,000,000 bytes (measured every 20 tasks) | `new` |
| P8 | 12 sampled lifetimes rerun identically | all arms |

P5: a memory belongs to the first world in whose visit she acted from it in more than half the
tasks. Tasks begun in unfinished (scratch) notes, and memories no world has claimed, are not counted
as another world's.

"False" in P6: a fact that no single visited world accounts for, memory by memory. "Kept" is every
memory she is not in, and the confirmed state of the one she is in.

**The stage passes only if every row passes and the replay agrees.**

## P3, the exact calculation (`measure.py`)

1. Each lifetime gives, for her, for the learner new to D and for `truth`, the share of D's 20
   questions solved after k = 0, 1, ..., 30 learning tasks in D (persistent context).
2. At each k the shares are averaged over all lifetimes.
3. *Tasks to 90%*, n, is the first k at which that average is at least 0.90. A curve that never gets
   there by 30 counts as n = 31 and is marked as not reaching it.
4. Tasks saved = n(new learner) − n(arm). Saving = tasks saved / n(new learner).

P3 passes only if all four hold:

- **Measurable:** the new learner and `truth` both reach 90% by 30, and `truth` saves at least one
  task.
- She reaches 90% by 30.
- **At least 80% of the ceiling:** 5 × her tasks saved ≥ 4 × `truth`'s tasks saved (whole numbers,
  no rounding). For example, if `truth` saves 6 she must save at least 5.
- **Reliably better than new:** the 95% lower bound of her saving is above zero. The bound is the
  2.5th percentile of her saving over 10,000 resamples of whole lifetimes with replacement (the same
  lifetimes for all three curves in a resample; generator seed 80000).

Also reported, not judged: the ratio of the two savings and its 95% interval over the same
resamples; `truth`'s own lower bound; the strict-reading curves.

**The original target** (at most half a new learner's tasks, and the lower bound of the saving over
25%) is computed from the same curves and reported beside P3. It failed in development: on 48
used-world lifetimes she and `truth` both took 8 tasks against 14, with lower bounds of 23%. It no
longer decides the stage. The revised target was proposed after seeing that failure.

The revised rule applied to the saved development curves: it passes on both 48-lifetime samples
(lower bounds 23% and 28%) and **fails on the 22-lifetime sample** (she 8, new 12, `truth` 8; lower
bound −71%). A pooled curve crossing 90% is a jumpy statistic, so this row can fail by chance.

## Fallback conditions

| | Condition | What happens |
|---|---|---|
| F1 | fewer than 4 usable sets | no run. Authors replace only the worlds that failed eligibility, from the same brief, knowing pass or fail |
| F2 | 4 to 7 usable sets | more seeds, to at least 48 lifetimes (`eligibility.seeds_for`) |
| F3 | P3 not measurable | P3 is not passed. No other measure, longer curve or second sample takes its place |
| F4 | the run is interrupted (crash, power) before a summary is saved | remove the partial `results/`, rerun the identical commit, record that this happened |
| F5 | a code defect is found after the fresh worlds exist | nothing is judged from them; fix on used worlds, register again, new fresh worlds |
| F6 | a rerun lifetime differs, or the replay disagrees | the stage is not passed |
| F7 | any row fails | the stage is not passed and Stage XIX is not started |

## Reported, not judged

These are weaknesses known before the run. No row covers them, so passing this stage does not show
they are gone. They are measured on the fresh worlds:

- **Temporary misfiling.** Observations from a new world are filed under the old memory's working
  notes until she notices. Checked after every task: how many facts, for how long, how often.
- **Twin worlds.** A world with A's choices and B's prerequisites and locks contradicts nothing she
  holds. In development 21 of 22 such lifetimes ended with a corrupted memory (`stress.py`, run on
  the first two seeds of every set, with the 12-task and 3-task switching schedules).
- **Inside one world** she is meant to be exactly the Stage XVII learner: every learning action,
  stored fact and examination answer compared, three seeds per world.
- **The strict reading** of every examination.

Known and not measured here:

- **Unfamiliar rule shapes.** All fresh worlds of this stage are of the one shape her first two
  explanation tiers express. On other shapes (development only) she is partly successful and can
  end with wrong beliefs; see `DEVELOPMENT.md`. That belongs to Stage XIX.

## What is written and not learned

The planner, the choice of memory, the checks that set a memory aside, the one-step following of
another memory after a failure, and their thresholds are written by the implementation session and
tuned on used worlds. What is learned is each world's choices, prerequisites and locks.

## Record and replay

`results/final-1.json.gz` holds every learning action, every examination question's actions, the
D training actions, the misfiling traces and every stored fact at the end of each lifetime.
`py -3.12 -m stage18.study replay` runs the logged actions through the worlds without any learner,
checks the stored facts against the rules and recomputes every row.

## Commands

    py -3.12 -m stage18.eligibility record
    py -3.12 -m stage18.study final
    py -3.12 -m stage18.study replay
