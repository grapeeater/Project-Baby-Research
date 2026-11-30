# Stage XVIII development, on used worlds only

This is the record of development before registration. The transfer target as first written fails in
development; the owner replaced it (see "The transfer target"). Raw files are in `dev/`.

| Script | What it measures |
|---|---|
| `dev_locks.py` | whole lifetimes A, B, C, A, D as the registered run would be, three arms (`--no-locks` removes the lock rules) |
| `dev_transfer.py` | D learning curves against a new learner and against ceilings |
| `dev_misfile.py` | where facts observed in the wrong world end up, including stress schedules |
| `dev_change.py` | the Stage XVI requirements: a changed law inside one world |
| `dev_identity.py` | inside one world, every action against the Stage XVII learner |
| `dev_forms.py`, `dev_forms_locks.py` | new prerequisite and lock rule shapes, from experience |

`CLARIFICATION.md` records the owner-approved reading of the examinations.

## What was wrong

The Stage XVII learner keeps one memory. Moved between worlds she keeps the first world's proven
prerequisites and stores false ones (`dev/worlds-1.json`; confirmed by Fable's audit in 24 of 24
lifetimes).

## The design (`learner.py`)

Separate memories, none labelled. Each is judged by how well it predicts what her actions do. When
evidence turns against the memory in use it is put back to its last confirmed state, and no stored
memory is written until she knows where she is. A new memory may entertain another world's
prerequisite and lock rules as guesses, never as facts. A third tier of explanations (`forms.py`)
covers rules made of several short conditions.

Added since the first development report:

- **Following another memory after a failure.** While learning, when something has failed on a
  target, she next does what another memory would do about it (its prerequisite first, then the
  choice it has seen work). Only the action changes; nothing is stored. Not used in examinations,
  where it spent the spare actions (strict return probes fell from 94% to 87% when it was).
- **Paired evidence about known worlds.** A known world that foresaw lock proofs also gains weight as
  a source of prerequisite guesses, and the reverse.
- The misfiling checks below.

## Where development stands

22 used-world lifetimes with lock rules (`dev/locks-8.json`; one set is left out because two of its
worlds share more than half their choices).

| Target | Result | Strict reading | Old one-memory learner |
|---|---|---|---|
| Return probes at least 90% and within 5 points | 100%, drop 0: **met** | 94.5%, drop 5.5 | 0.2% |
| First 10 tasks back at least 90% | 99.5%: **met** | | 39% |
| Probes of A after B and C, drop at most 3 points | 0: **met** | 5.5 | 99.8 |
| Wrong-world actions under 2% | 0.2%: **met** | | 72% |
| False kept facts, and at each visit's end | none: **met** | | 37,971 |
| Memory under 16 MB | 10.5 MB: **met** | | |
| Tasks to 90% in D at most half a new learner's, lower bound of the saving over 25% | 8 against 12: **missed** | same | |

The Stage XVI rows all pass (14 tasks to 90% against a limit of 15, as the old learner;
`dev_change.py`). In 7 of 48 of those lifetimes a changed law was still taken for a new world. Inside
one world she did exactly what the Stage XVII learner does in 24 of 24 lifetimes of 150 tasks.

## The transfer target

D has A's prerequisite and lock rules and a choice rule of its own, which has to be learned from
nothing. So the most that can be carried over is A's rules. `truth` below is a learner handed the
true prerequisite and lock rule for every pair.

| Sample | Her | `truth` | New learner | Half of new |
|---|---|---|---|---|
| 22 lifetimes of the usual sets | 8 | 8 | 12 | 6 |
| 48 drawn lifetimes (`dev/transfer-wide-2.json`) | 8 | 8 | 14 | 7 |
| 80 D worlds, no earlier visits (`dev/ceiling-1.json`) | not run | 7 | 14 | 7 |

On the 48, the size of a full registered run, she saves 43% of a new learner's tasks with a 95% lower
bound of 23%, and so does `truth`: both halves of the target are missed, by her and by a learner that
knows the true rules. (The same test two small code changes earlier gave a lower bound of 28.5%,
`dev/transfer-wide-1.json`: the bound sits close to the 25% line and moves with the draw.) On the 22
the lower bound is below zero.

**Decided by the owner, 29 November 2026** ("Option 1 approved"): she saves at least 80% as many
tasks as `truth` saves on the same worlds, and the 95% lower bound of her saving over a new learner
is above zero, on at least 48 lifetimes. It was thought of after seeing the written target fail. The
exact rule and the fallbacks are in `PROTOCOL.md`; the original target is still computed and
reported.

Without lock rules the same worlds, tasks and measure give 8 against 11: missed as well
(`dev/nolocks-1.json`). The earlier "8 against 18, met" used a different task generator
(`dev_run.py`) and should not be compared with the numbers above.

Why the target sits at the ceiling: a new learner and `truth` differ only by what there is to know
about prerequisites and locks, and that is about half of what a new learner needs in D. Beating it
would take faster learning of choice rules, which is the Child's learner, not this stage's.

## Filing facts under the wrong world

The first observations in a new world can be indistinguishable from the old one, so some are filed
under the old memory's working notes until she notices. `dev_misfile.py` follows every memory against
the true rules of the world it was created in.

Two ways such facts became permanent were found and closed:

1. A memory created just before another switch is too young to be judged, and took the next world in
   as "a changed law". A young memory is now left as soon as a choice it has seen work is
   contradicted, and a second choice law becomes permanent only once it agrees with the first on at
   least 40% of 16 or more shared choices.
2. Where two worlds' choices happen to agree for a few tasks, the second law was confirmed before
   the difference showed. The same rule closes this.

Also added: a success that the memory's own proven non-prerequisites rule out now counts against it
(it was silently dropped).

| Schedule (22 lifetimes each) | False facts in kept memory, ever | Longest in working notes |
|---|---|---|
| A, B, C, A, D at 120 tasks a visit | none | 5 tasks |
| A, B, C cycling every 12 tasks | none (1 lifetime ended corrupted before the fix) | 12 tasks |
| A, B flickering every 3 tasks | none | 5 tasks |
| A "twin": A's choices with B's prerequisites and locks | **21 of 22 end corrupted** | 120 tasks |

**The twin case is a limit, not fixed.** After 90 tasks she holds facts on about 440 of 4,032 pairs.
A world with the same choices and another prerequisite rule contradicts nothing she holds and looks
like A with unexplored pairs; her success falls to about half and nothing says why. The guarantee
holds for worlds that differ in their choices, which is how worlds are defined for this stage and
what eligibility checks. It does not hold in general.

A young memory also no longer raises statistical doubt: in 1 of 24 single-world lifetimes its
ordinary early failures made her discard her first world and invent a second.

## New rule shapes, from experience

150 ordinary tasks, then unseen probes. No false facts stored; one memory each.

Prerequisite shapes (`dev/forms-1.json`, 8 lifetimes each):

| Shape | Old learner, unseen | New: unseen / long chains | Lifetimes with a wrong belief |
|---|---|---|---|
| three conditions | 12.5% | 100% / 100% | 0 |
| either of two | 12.5% | 100% / 100% | 0 |
| switched by a value | 6.9% | 99.4% / 98.8% | **2** (both in `k1`: 40 and 78 pairs) |

Lock shapes, the Stage XVII audit's (`dev/oddlocks-1.json`, 8 lifetimes each; old to new):

| Shape | Order traps | Route traps | Wrong lock beliefs of 4,032, mean |
|---|---|---|---|
| either of two | 56% to 100% | 25% to 100% | 0 |
| usual shape or a second rule | 46% to 100% | 13% to 88% | 1 |
| usual shape and a third condition | 53% to 100% | 27% to 67% | 79 |
| product | none built | 40% to 97% | 27 |
| same values reordered | none built | 44% to 61% | 131 |

Partly learned: the third condition and the reordering. Only the two "either" shapes offer enough of
the registered lock tasks to appear in a registered run. The wrong beliefs left in the harder shapes
are a risk for Stage XIX gate J5.

## Things tried that failed, kept for the record

- Switching memory on one task's evidence: she bounced between memories (`dev/persist-1` to `-4`).
- Waiting for positive proof before switching while practising: the first task back in a known
  world failed 95% of the time.
- Switching sooner while practising: raised the first task back but cost the rule-change row (14 to
  16 or 17 tasks).
- Following every borrowed belief until a proof appeared: nothing was ever tested, so the right
  world was never identified. She now follows one borrowed rule per learning task.
- Heeding all memories' beliefs on the first move: returned-world failures doubled.
- Scoring borrowed rules by failures they explain: favoured rules that merely believe more.
- Copying a memory with `copy()`: silently rebuilt her explanations, so a single world did not
  behave as before.

## Measures to be fixed at registration

- **Tasks to 90% in D**: frozen probes after each D task, pooled over lifetimes, first task count at
  which the pooled share reaches 90%.
- **Examinations**: persistent context decides, strict is reported (`CLARIFICATION.md`).
