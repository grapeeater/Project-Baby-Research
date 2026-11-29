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

## Where development stands (not registered)

24 used-world lifetimes per row, 21 with locks (one set shares more than half its choices between
two worlds and would be ineligible). Latest runs: `dev/persist-*.json`, `dev/locks-*.json` (highest
numbers).

| Target | No locks | With locks |
|---|---|---|
| Return probes at least 90% and within 5 points | 96.2%, drop 3.8: met | 94.3%, drop 5.7: **missed** |
| First 10 tasks back at least 90% | 91.3%: met | 89.0%: **missed** |
| Tasks to 90% in D at most half a new learner's | 8 against 18: met | 9 against 12: **missed** |
| Probes of A after B and C, drop at most 3 points | 3.8: **missed** | 5.7: **missed** |
| Wrong-world actions under 2% | 0.2%: met | 0.3%: met |
| False kept facts, and at each visit's end | none: met | none: met |
| Memory under 16 MB | about 6 MB: met | about 7 MB: met |

The lower bound of the transfer saving was not computed for the no-lock run. With locks it is
below zero.

The Stage XVI rule-change rows, rerun with the new learner (`dev_change.py`), all pass, with 14
tasks to 90% against a limit of 15, the same as the old learner. In 9 of 48 of those lifetimes a
changed law was still taken for a new world.

Switching sooner while practising raises the first task back (about 5% to 86% success) but costs
the rule-change row (14 to 16 or 17). The threshold in the code favours the rule-change row.

The new rule shapes (`forms.py`) have been tested only offline: the covers recover three shapes the
Stage XVII learner cannot express from 40 or more sampled proofs. Whether lifetimes supply enough
(`dev_forms.py`) has not been run.
