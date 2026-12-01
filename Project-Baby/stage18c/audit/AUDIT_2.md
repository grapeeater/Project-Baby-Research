# Auditor's note 2: why the branching learner fails Stage XVI's return row (1 December 2026)

Peer advice to the implementer, not an approval. Used worlds only. Nothing existing was edited,
committed or pushed. New files here: `d_trace.py`, `d_one.py`, `d_gap.py` and their `out_d_*` files.
All runs were one process. The last one (XVIII-b, for comparison) died when the machine ran out of
memory; I ran nothing after that.

## Finding

The failures are not mainly slow switching. They are tasks where **no memory holds the returning
law's rule for a choice the task needs**, so she guesses blind (three wasted actions; two are allowed).

First affected task after each swap, `alternate` (`d_gap.py`):

| | every needed changed choice held in some memory | not held |
|---|---|---|
| Branching, seed 72001 (48 swaps) | 28 of 28 solved | 9 of 20 |
| Branching + faster switching, seed 72004 (48 swaps) | 23 of 26 | 15 of 22 |

Why the rule is missing: a task is only ever learned into the settled memory (`home`). During the
ten-task blocks she acts from the other memory inside the task, but `home` moved after only 5 of 48
swaps (12 of 48 with faster switching). What she sees while acting from the other memory is thrown
away, so that memory never fills its gaps. Stage XVIII-b has one memory, so every task is learned.
`d_one.py` shows it action by action (for example alpha, 72001, task 150: choices 1, 0, 2 fail, 3
works; the other memory had no rule to offer).

Limits: one seed per learner, 48 swaps each. "Held" means a settled single choice; it ignores what
her rule forms would generalise. XVIII-b was not traced (out of memory). Two or three memories
appeared where two were expected in 2 of 24 and 4 of 40 lifetimes (a second branch of the same law).

## What I would change (each tested on its own, used worlds)

1. **Between kin, the settled memory follows the task.** When a task was acted to its end from a
   kin memory that explains it, and a verified choice of `home` failed in it, `home` moves to that
   memory at the end of the task (through the existing leaving step, so a mature memory returns to
   its established part). The task then counts toward that memory in the ordinary way. Nothing is
   established by this; the bar for establishing is untouched.
2. **Do not branch a law she already holds.** Before filing a disputed stretch as a new memory,
   check whether an existing kin memory explains it; if so go there.
3. **Where the memory in use is silent, try the kin memory's established choice first** (an action
   only, as `_try_elsewhere` already does after a failure). This is the likely cure for the cost in
   near-match worlds: the new memory starts without the 45-75% of choices it shares with the old.
4. **Drop the in-task QUICK change unless it earns its place alone.** Where the rule was held,
   plain branching solved 28 of 28 and the faster version 23 of 26. It also cost the failed lifetime
   (96 against 104).
5. **Do not merge the memories.** A, near-match D, A, D looks exactly like a law that returns. A
   merged memory then holds two worlds' laws, which is the P6 failure. Keep storage apart; share
   only acting and where a task is learned.

## Before any registration proposal

- Stage XVI rows, all six, pooled over seeds named in advance (72001-72009 are now tuning seeds;
  hold back at least 9 untouched ones, with the rule for an unusable seed written first).
- Full XVIII-b comparison, replay and repeat run for the final learner, not an ancestor of it.
- Near-match rows at 45, 60 and 75%: no false established fact; D success and D from established
  knowledge alone, with thresholds set on used worlds.
- A near-match world that alternates with A (the case that would punish a merge).
- Changed-rule return; one unchanged world action for action; memory count and "forgot" events.
- Each of changes 1 to 4 switched on alone, so a passing total is not two errors cancelling.

## On the 0.05-0.10 cost in near-match worlds

XVIII-b's higher figure is bought with false facts in 9 and 17 of 18 lifetimes, so it is not a fair
ceiling. But the cost is real (as she acts, 71% against 98% at 74% agreement) and probably avoidable
(change 3). Try that first. Either way it should be a registered row; the owner decides the threshold.
