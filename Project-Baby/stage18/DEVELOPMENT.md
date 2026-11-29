# Stage XVIII development, on used worlds only

Nothing here is registered. Raw files are in `dev/`; the scripts are `explore.py`, `dev_run.py`
(no locks), `dev_locks.py` (lock worlds, three arms), `dev_change.py` (a changed law inside one
world) and `dev_forms.py` (new rule shapes).

## What was wrong

The Stage XVII learner keeps one memory. Moved between worlds she keeps the first world's proven
prerequisites and stores false ones (`dev/worlds-1.json`; confirmed by Fable's audit in 24 of 24
lifetimes).

## The design that came out (`learner.py`)

Separate memories, none labelled. Each is judged by how well it predicts what her actions do. When
evidence turns against the memory in use it is put back to its last confirmed state, and no stored
memory is written until she knows where she is. A new memory may entertain another world's
prerequisite and lock rules as guesses, never as facts. A third tier of explanations (`forms.py`)
covers rules made of several short conditions.

## Things tried that failed, kept for the record

- Switching memory on one task's evidence: she bounced between memories (`dev/persist-1` to `-4`).
- Waiting for positive proof before switching while practising: the first task back in a known
  world failed 95% of the time.
- Following every borrowed belief until a proof appeared: nothing was ever tested, so the right
  world was never identified. She now follows one borrowed rule per learning task.
- Heeding all memories' beliefs on the first move: returned-world failures doubled.
- Scoring borrowed rules by failures they explain: favoured rules that merely believe more.
- Copying a memory with `copy()`: silently rebuilt her explanations, so a single world did not
  behave as before.

## What cannot be avoided

The first observations in a new world can be indistinguishable from the old one, so some are filed
under the old memory until she notices. They are removed then. "Kept" knowledge (every memory she
is not currently in, and the confirmed state of the one she is in) is measured separately from her
working notes.

## Measures chosen before registration, with the alternatives

- **Tasks to 90% in D** (the transfer target): frozen probes after each D task, pooled over
  lifetimes, first task count at which the pooled share reaches 90%. The pooled reading follows
  Stage XVI. The rolling 10-task window of the feasibility note cannot go below 10 and is dropped,
  so the handoff's "at most half" stands unchanged. A per-lifetime mean or median gives different
  numbers on the same data; both are reported.
- **Return probes**: each probe by a separate frozen copy, so nothing learned in one probe helps the
  next.
