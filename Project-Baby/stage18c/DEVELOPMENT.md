# Stage XVIII-c development (30 November 2026, used worlds only)

**Not registered. Not ready for formal evaluation yet: the full comparison has not completed.**
Stage XVIII-b's failure stands. No requirement is changed. Recovery of the earlier attempt:
`RECOVERY.md`.

## The failure

Lifetime `q7+q8+q9+q10`, seed 99006. She stayed in A's memory through D and opened a second law.
D's law agreed with A's on 30 of 56 comparable choices at D task 19 and 53 of 120 at the end.
A changed rule keeps about half, so agreement cannot tell the two apart. At D task 93 four D rules
were established in A's memory.

## The change (`learner.py`)

Once a memory is mature, nothing new is established in it while the rules she acts on hold a choice
that no established law of that memory holds for the same situation. No new constant. Nothing about
how she chooses, learns or identifies worlds is edited.

## Results so far

| Check | Stage XVIII-b | Stage XVIII-c | Raw |
|---|---|---|---|
| Failed lifetime: tasks with a false established fact | 27 | **0** | `failed.py` |
| Same: every learning action equals the saved formal run | yes | yes | |
| Same: success by visit | 111 109 109 120 101 | identical | |
| Same: facts established / held at end | 4247 / 5120 | 4239 / 5120 | |
| Same: established knowledge alone | 95-100% | identical | |
| One unchanged world, 24 lifetimes: actions, established facts | | no difference | `dev/single-1` |
| Stage XVI rule change, 3 seeds, six rows | all pass | identical figures, all pass | `dev/change-1` |
| Unit tests (5 new, 14 earlier) | | 19 pass | |
| **Changed rule, another world, back: first 5 affected tasks** | **63.3%** | **53.3%** | `dev/return-1` |
| Same: all 30 tasks back | 81.0% | 78.1% | |

## The cost

A real rule change inside a world is never established in a mature memory, so it is discarded when
she leaves and has to be learned again on return. The last two rows are that cost, on 24 lifetimes
per learner. A larger repeat (12 seeds) was stopped by low memory and has not run. No registered
row covers this ability.

Keeping the disputed law through departure was considered and not built: the same state arises when
another world's tasks are misfiled, and discarding on departure is what clears them. Which matters
more is the owner's decision.

## Not done

- The comparison on the formal run's 54 lifetimes and 216 switching runs. It was stopped by low
  memory and had saved nothing; it now keeps each finished run and resumes.
- Replay and repeat-run verification of that comparison.
- The larger repeat of the return test.
- A registration, an author brief and fresh worlds. `q1`-`q12` are used.

## Commands

    py -3.12 -m stage18c.failed
    py -3.12 -m stage18c.study compare stage18c/dev/compare-1 3      3 workers; resumes
    py -3.12 -m stage18c.study replay stage18c/dev/compare-1
    py -3.12 -m stage18c.study verify stage18c/dev/compare-1
    py -3.12 -m stage18c.preserve return 12
    py -3.12 -m unittest stage18c.test_stage18c
