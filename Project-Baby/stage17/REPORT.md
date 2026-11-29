# Stage XVII result: every registered row passed (2026-11-29)

One run, commit `fc053e4`, on seven new eligible worlds (`m1`-`m5`, `m7`, `m8`), 24 lifetimes each,
3,360 tasks of each kind per arm. Sixteen rerun lifetimes reproduced exactly. Not yet audited.
Raw results: `results/final-1.json`. Protocol: `PROTOCOL.md` (registered at `ed365da`).

## Results, pooled

| Row | Requirement | Child | new | unlearned | untrained |
|---|---|---|---|---|---|
| R1 long, no locks | at least 85%, 75% per world | 99.9% | **99.9%** (lowest 99.4%) | 99.9% | 0% |
| R2 setback, no locks | at least 80% | 99.97% | **99.97%** | 99.97% | 0% |
| R3 no loss against Stage XVI | within 2 points | | **no difference** | | |
| R4 short tasks | at least 95% | 99.97% | **100%** | 100% | 0% |
| P1 long, with locks | at least 85%, 75% per world | 46.9% | **99.9%** (lowest 99.4%) | 46.8% | 0% |
| P2 short minus long | at most 10 points | | **0.1** | | |
| P3 setback, with locks | at least 80% | 81.0% | **100%** | 81.1% | 0% |
| P4 order dead ends | at least 85%, above Child | 44.8% | **99.97%** | 44.8% | 0% |
| P5 route dead ends | at least 85%, above Child | 44.0% | **99.6%** | 35.3% | 0% |
| P6 shortest valid route | at least 80%, above Child | 51.1% | **99.9%** | 92.8% | 7.4% |
| P7 actions / shortest | at most 1.15 | 1.000 | **1.000** | 1.000 | none solved |
| P8 looks bought: needed / not | at least 90% / at most 10% | no such action | **99.9% / 0%** | 99.9% / 0% | 0% / 0% |
| P9 slowest decision | at most 1 s | 0.05 s | **0.02 s** | 0.07 s | 0.16 s |
| Z1 false stored knowledge | none | | **none** | | |
| Z2 peak learned memory | under 16,000,000 | | **5,758,966 bytes** | | |

Q0 (7 eligible worlds), L1 and L2 also passed. Paired gains, mean and 95% lower bound: order dead
ends over Child 55 points (53), route dead ends 56 (52), shortest route 49 (47); over `unlearned`
55 (53) and 64 (59). The Stage XVI learner matched the Child to within 0.3 points on every row.

## Learning from experience

| Training tasks seen | 5 | 20 | 50 | 150 |
|---|---|---|---|---|
| Order dead ends solved | 5% | 77% | 99% | 99.97% |
| Route dead ends solved | 1% | 59% | 94% | 99.6% |

A lifetime ended with 40 proven locks on average (fewest 14).

## The weak case

One lifetime of 168 (`m2`, seed 97023) solved 6 of 20 route dead ends. Replayed after the run: it
had proven only 10 prerequisites, and each of the 14 failed tasks involved a prerequisite she never
discovered. Her choices and lock beliefs were not at fault. The pooled and per-world rows hide this.

## What this shows, and what it does not

**Shows:** on unseen worlds she learns, from locks she watches happen, which targets lock which, and
with that knowledge a planner avoids dead ends she otherwise walks into. Removing the lock knowledge
returns her to the Child's level on order dead ends; with nothing learned the planner solves nothing.

**Does not show:**

- **Learned planning.** The planner (order to avoid locks, shorter route, when to look) was written
  by the implementation session. She learns the rules it consults.
- **Richer rules.** Authors were told the rule shape she can express, and the worlds were selected
  from the rules alone for being expressible and for having locks that matter. Results are at ceiling
  on such rules; that says nothing about rules outside them.
- **Lock learning in P6 and P8.** Route length and looking barely depend on lock knowledge
  (`unlearned` 93% and 99.9%). They rest on prerequisite and choice knowledge.
- **A comparison for looking.** Neither older learner has the look action.
- **New long-task or setback ability.** Without locks the Child already does both (R1, R2). With
  locks it does not do long tasks (47%), so P1 mostly measures lock knowledge. The Child also meets
  P3's bar (81%).

## Integrity notes

- Four separate agents wrote the worlds from `AUTHOR_BRIEF.md`. Their transcripts were checked,
  printing only tool names, paths, imports and listing commands: each read `stage11/env.py` and its
  own files, plus its own background-task output. Their scratch scripts imported only `env.py` and
  their own worlds. Each ran the check repeatedly until it passed (the `m5`/`m6` author over 30
  times); the check reports pass or fail only.
- `m6` is ineligible: its lock rule repeats that of an earlier new world, which the authors' check
  does not compare against. It was not run.
- The recorded SHA-256 of `m1` and `m2` is of the files as written (CRLF). Git stores them with LF
  (`2c61f6ee…`, `2d591dfe…`). The contents are otherwise identical.
- The implementation session did not read any world before the run.
- No learner, task, measure or threshold changed after `ed365da`.

## For the Stage XIX gates

J3 asks each planning target to be above the Child control. Setback recovery cannot meet that: the
Child already holds it. It should be carried as a kept ability, as the owner directed.

No promotion is claimed.
