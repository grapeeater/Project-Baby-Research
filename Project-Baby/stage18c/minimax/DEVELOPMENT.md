# Stage XVIII-c development log (30 November 2026, used worlds only)

## What failed, and why

Stage XVIII-b's P6 failed: one lifetime of 54 ended with one false established fact.  The fact was
`('c', 1, 0, 0, 3, 0, 2)` in A's memory: a choice rule of world D, true in D and false in A.

`stage18c/trace_p6.py` traces the lifetime (`q7+q8+q9+q10`, seed 99006) with the Stage XVIII-b
learner unchanged.  The path:

1. D shares A's prerequisites and locks and has another world's choices.  It therefore looks like
   A with a changed rule.
2. While D was visited, the learner stayed in A's memory.  Its working view acquired a second
   choice context for D's law (the ordinary Stage XII mechanism).
3. `_classify` calls a task "clean" when the choices it shows are held by the union of the
   established rules and the working view's rules.  The working hypothesis therefore certified
   itself: a D choice looked "held" because the view held it.
4. `_establish` builds its hindsight map the same way, so later D tasks bore out earlier D tasks.
5. The candidate was accepted because `two_worlds` needs sixteen comparable choices before it can
   call two laws two worlds.  At four rules it could not judge, and the mixed candidate became
   established knowledge.

The false fact stayed in A's core for the rest of the lifetime.

## The fix

`stage18c/learner.py`.  Same architecture, one extra rule at the boundary where unverified tasks
become established knowledge:

> A task may enter the established part of a memory only while the memory's world is identified.

When a candidate would give the established part a second choice law, the two laws must be
positively identified as one world's before the candidate is promoted: at least sixteen
comparable choices, and at least half of them agreeing.  Below that, the question cannot be
answered and the learner does not answer it.  The facts stay hypotheses in the working view; she
keeps acting on them; they are still counted and reported as assumptions with their consequences;
they are never called knowledge.

Refused tasks stay in the pending list, so the evidence survives and the question can be settled
later with more observations.

## Development results

| Check | Result |
|---|---|
| The failing lifetime itself (`q7+q8+q9+q10`, seed 99006) | 0 of 600 tasks with a false established fact (was 27); D success 101/120, unchanged; A's established law unchanged |
| Stage XVI adaptation (`stage18c.dev_preserve change`, 16 conditions, one seed) | identical to the Stage XVIII-b learner on all six rows: first 30 after the change 0.833, tasks to 90% 14, late 0.993, on return 0.854, unaffected probes 1.0, false knowledge 0; a changed law taken for a new world 2 of 16, same as before |
| Single world, 60 tasks | the established rules are identical to Stage XVIII-b's; one memory |

Raw development output is in `stage18c/dev/`.
