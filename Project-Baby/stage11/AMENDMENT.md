# Stage XI amendment to C5

Approved by the owner on 2026-11-28. Written **after development and before any final run**. The
sealed family had not been read or run by the implementation session. `PROTOCOL.md` and
`DEVELOPMENT.md` are left as they were.

## Why

The registered C5 asked the change-detection belief to beat simple switching between memories.
In development it did not: `baby` failed 1.42 episodes against `ablated` 1.46 (`alternate`, episodes
120-179). In deterministic worlds one surprise identifies the world, so there is nothing to weigh.
That gate tested one design against another, not whether an earlier capability is integrated and
reused. It was proposed by the implementation session.

## Revised C5: contextual memory is integrated, reused and needed

"No memory" is the `conventional` arm: the same code limited to one context, revised in place. (With
one context the belief is inert, so contextual memory is the only difference.)

All three must hold:

- **C5a Harm from removal.** Failed episodes in `alternate` 120-179, pooled over families: `no memory`
  at least 10% more than `baby`, and the paired lower bound of the difference above 0. These are the
  same thresholds as the registered C5.
- **C5b Used.** In each family, over the six later switches (10-episode blocks), Baby changes which
  memory she is using in at least half.
- **C5c Reused.** In each family, of the switches where she changed memory, at least 90% were handled
  by an already stored memory, with no new one created.

The `ablated` comparison (belief removed) is still run and reported as a finding. It gates nothing.

## Everything else is unchanged

C1-C4, C6, C7, seeds, budgets, arms, conditions and probes are as registered. Development had shown
`conventional` failing far more than `baby`, so **C5a was expected to pass when this was written**. It
is not a demanding test. C5b and C5c had not been measured when written.

## Two robustness changes to the harness

Made before the freeze so an unseen family cannot crash the run: if no scene can be built for a
training episode the generator draws again, and if every 3-target set for a probe was seen in training
it may use 4 or 5 targets (still within "3-5").

## First development measurement of the amended gate, and a learner fix

Recorded before the freeze. With the learner as it was at `f507971`, C5c **failed** in development:
reuse 88.9% (`alpha`) and 87.9% (`beta`), against 90%. C5a and C5b passed.

Cause: a memory copied from another world kept untested guesses, and such a guess could veto a return
to that memory, so a new one was created. Fix in `learner.py`: a rule a memory has never seen work no
longer counts against returning to it. The 90% threshold was not changed. After the fix, development
reuse was 94.4% and 93.1% (changed 100% and 93%, new-memory totals 64 to 53), C1, C2, C4 and C6
stayed passing, and no stored rule was false.

Because the fix was made after seeing that C5c failed, development cannot show how C5c would behave
on unseen data. Only the final run does.
