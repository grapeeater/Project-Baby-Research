# Stage XVIII feasibility, on used worlds only (2026-11-29)

Nothing is registered or built. `py -3.12 -m stage18.explore`; raw rows in `dev/worlds-1.json`.
Eight sets of used worlds, four seeds each. A lifetime visits A, B, C, A (120 training tasks each),
unannounced. Worlds have no locks here.

- `current`: the Stage XVI learner, one memory.
- `oracle`: told which world it is in, one learner per world. An upper bound, not a candidate.
- `wiped`: a new learner at each switch (the handoff's control).

| | current | oracle | wiped |
|---|---|---|---|
| Success in B, last 30 tasks | 45% | 100% | 100% |
| False stored facts at the end of C | 174 | 0 | 0 |
| A's frozen probes on return, before practice | **0%** | 100% | 0% |
| Return to A, first 10 tasks | 40% | 100% | 55% |
| False stored facts at the end of the return to A | 227 | 0 | 0 |

## A real defect

Moved between worlds, the current learner mixes them. Prerequisites proven in A stay "proven" in B,
and contrary observations are silently dropped. This breaks her rule of storing no false knowledge.
It has not shown up before because every earlier lifetime stayed in one world.

## Noticing a switch is not automatic

In 19 of 32 lifetimes, 40 tasks in B never contradicted a prerequisite proven in A: she completes
what she believes is required first, so the belief is never put to the test. A switch has to be
noticed from choices that stop working.

## One handoff target cannot be met

"Episodes to reach 90% in D at most half those of a new learner" (D has A's prerequisites with new
choices). Measured with the rolling 10-task window used in Stage XVI:

| D | Tasks to 90% | Success in first 30 |
|---|---|---|
| New learner | 17.3 mean, 17 median | 82% |
| New learner handed all of A's proven prerequisites (the most transfer can give) | 12.6 mean, 11 median | 90% |

The window needs at least 10 tasks, so half of 17 cannot be reached by anything. Even perfect
transfer saves about a quarter of the tasks.

**Proposed replacement:** failed tasks among D's first 30, against a new learner, with the 95% lower
bound of the saving over 25% (the handoff's own lower-bound figure). Perfect transfer saves about
45% here (18% failures down to 10%). "At most half" is dropped, since perfect transfer does not
quite reach it either.

## Proposed design, awaiting the owner's approval

1. A separate memory per world (prerequisites, choices, locks), none labelled.
2. She decides which memory fits from what her actions show, and starts a new one if none does.
3. Nothing is written into a memory until the episode has not contradicted it, so a few tasks in an
   unrecognised world cannot leave false facts behind.
4. A new world's memory may start from another's prerequisites as hypotheses only, never as facts.

The other handoff targets (return probes, first 10 on return, interference, wrong-world actions
under 2%, zero false knowledge, 16 MB) are kept as written. The oracle shows the return and
interference targets are reachable; how quickly a switch can be noticed is still to be shown.
