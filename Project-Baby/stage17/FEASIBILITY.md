# Stage XVII feasibility, on used worlds only (2026-11-29)

Nothing is registered. Sixteen used reachable worlds, seeds 72001-72004, 150 ordinary training
episodes, then frozen tests. The Child is the control, as the handoff requires. Raw files in `dev/`.

| Handoff row | Target | Child | Stage XVI learner | Reading |
|---|---|---|---|---|
| Unseen long tasks, 16-20 actions (1,280) | at least 85%, 75% per world | 99.6%, lowest world 94% | 100% | already held |
| Drop from short to long | at most 10 points | 0.2 | 0 | already held |
| Actions on solved tasks / shortest | at most 1.15 | 1.002 | 1.000 | already held |
| Recovery after one reset target (1,280) | at least 80% | 99.9% | 100% | already held |
| Shorter of two routes, either suffices (1,232) | at least 80% | 48% | 48% | **a real gap** |
| Dead-end tasks | at least 85% | not buildable yet | | needs a new rule |
| Paid looks | 90% / 10% | no such action | | needs a new action |
| Decision time | no step over 1 s | 0.13 s slowest | 0.13 s | |

Task sizes: shortest solutions of 16, 18 and 20 actions (8-10 needed targets, 2 spare, a chain of
at least 5). The handoff's upper figure of 30 actions needs more than 12 targets.

## Why the first rows are already held

After 150 episodes in an expressible world she knows nearly every prerequisite and choice that a
task uses. A longer chain is more of the same step. Failed long tasks (Child) all involved a
prerequisite never proven.

## Consequence for the design

Under the handoff's rule, the already-held rows are not evidence of planning. They should stay as
requirements (removing them would weaken the stage) and be reported as abilities she already had.

For the remaining rows there is a second problem: choosing the shorter of two routes whose rules she
knows is a few lines of search written by the implementer. Passing it would test that code, not
anything she learned.

## Proposed design, awaiting the owner's approval

1. **Routes:** a task lists two goals and either one finishes it.
2. **Dead ends learned from experience:** a second hidden rule, in which finishing one target
   permanently locks certain others. A lock is visible when it happens. She must learn which targets
   lock which, with the same explanation machinery she uses for prerequisites, and then order her
   actions to avoid them.
3. **Paid look:** one attribute hidden until an action reveals it.

Item 2 departs from the handoff's wording (a shared action budget) and from "not a new learner
theory": it adds a second learned relation.
