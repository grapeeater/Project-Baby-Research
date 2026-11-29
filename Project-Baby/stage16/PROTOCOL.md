# Stage XVI protocol: adapting to changed rules, on unfamiliar worlds

Source: `stage14/ADOLESCENT_HANDOFF.md`; ordered by the owner on 2026-11-29, who asked for the
adaptation gain to be verified on genuinely unfamiliar worlds. Registered after feasibility on used
worlds and **before any fresh world exists**.

## Learner (`learner.py`, frozen with this file)

The Stage XVb learner with one change: after a choice fails, if another memory has verified a
choice for that dial and those attributes, that choice is tried next. With one memory (any unchanged
world) or before a failure, it acts exactly as before.

## Feasibility, on used worlds (`alpha beta toddler s2 g2 g7 f6`, seeds 72001-72012)

Raw files: `dev/used-1.json` (before the change) and `dev/used-2.json` (after).

| Measure | Target | Child | Stage XVb | Stage XVI |
|---|---|---|---|---|
| Affected success, first 30 episodes after a change | at least 75% | 71% | 87% | 87% |
| Affected episodes to reach 90% | at most 15 | 26 | 12 | 12 |
| Late affected success | at least 95% | 96% | 99.6% | 99.6% |
| First affected episode when a known law returns | at least 85% | 59% | 77% | 93% |
| Unaffected probes after the change | at least 95% | 99.9% | 99.9% | 99.9% |

The return failure was diagnosed before the change: of 115 failed returns, 90 began with a verified
choice from the other law failing where a hidden blocker could not be ruled out, so no memory was
switched. After it, 33 of 503 returns failed.

## Fresh worlds

- Eight families `h1`-`h8`, written by four separate agents (two each) from `AUTHOR_BRIEF.md`, after
  this file is committed. The implementation session does not read or run them except through
  `novelty.py` and `study.py`. The learner is not edited once they exist.
- `novelty.py` compares each world's prerequisite pairs with those of every used family. A world is
  `new` only if no seed overlaps a used or earlier fresh rule set by 90% or more. It also runs the
  interface check and records each file's hash.
- A world with interface problems goes back to its author (told only the problem list) before any
  run; the author's files are then re-hashed. Nothing else about a world may be changed.
- **Judged:** worlds that are `new` and whose prerequisite rule the learner's explanations can
  express on every final seed (`study.reachable`, as Stage XIV). The others are run and reported.

## Check

Seeds 95001-95024, run **once**, conditions `change` (law B from episode 90, of 180) and `alternate`
(as Stage XII). Arms `child`, `previous` (Stage XVb) and `new`.

Rows, judged on `new`, pooled over judged worlds:

| Row | Requirement |
|---|---|
| A0 | At least 3 judged worlds. Otherwise the check is inconclusive |
| A1 | Success on affected episodes among episodes 90-119 at least 75% |
| A2 | Success at the k-th affected episode after the change, pooled over lifetimes: the mean of the last 10 first reaches 90% at k of at most 15 |
| A3 | Success on affected episodes among 150-179 at least 95% |
| A4 | Success on the first affected episode after each switch (120, 130, ... 170) at least 85% |
| A5 | Unaffected probes after the change at least 95% |
| A6 | No false stored knowledge (added to the handoff's five rows) |

Also reported, not judged: every world separately, including unreachable ones; the median lifetime's
own episodes-to-90%; both other arms; a rerun of 16 lifetimes.

## Limits known in advance

- A2's reading ("rolling 10" over a pooled curve) is chosen here; the handoff does not define it.
  A window of 10 cannot report a value below 10.
- Worlds written by agents of the same model family may share habits that the novelty check, which
  compares only rule outputs, does not see.
- Prerequisites do not change between laws in this environment, so adaptation is to choice rules.

No promotion follows from this stage.
