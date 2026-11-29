# Stage XVb protocol: knowing what may be missing

Follow-up to Stage XV, ordered by the owner on 2026-11-29 to fix calibration (S4) and unnecessary
silence (S5) without changing the requirements. Registered after feasibility on **used worlds** and
before any run on the final seeds.

## Learner (`learner.py`, frozen with this file)

The Stage XV learner. It **acts identically**; only what it says about its confidence changes.

- Where no explanation fits and every step it expects is proven, it asks whether any unchecked pair
  from a needed target resembles a proven prerequisite: shares the values all proven prerequisites
  have in every signed sum of one or two attributes, and in all but at most one sum of three. If
  none does, its level is `clear` (a new fifth level). This is never stored as fact. It claims
  nothing with fewer than 20 proven prerequisites.
- Confidence is learned from the standard tasks are judged by (solved with at most two failed
  actions that were not deliberate tests), not from "no failed action at all".
- The size adjustment applies only to levels where something is known to be missing. Otherwise
  recent practice counts more (half-life 20 tasks).

## Feasibility, on used worlds (raw files in `dev/`)

`knowledge-1.json`: resemblance patterns were compared with hidden truth. Sums of up to two
attributes cleared 74% of complete tasks and no incomplete one; up to three, 91% and 91% right; one
near miss among the three-attribute sums, 86% and 95%. The last was chosen.
`episodes-1.json` to `-3.json`: the first version of `clear` also covered goals with no found
prerequisite and was badly overconfident in `f4` (stated 75%, actual 34%), so it was restricted.
The constants were chosen on seeds 72001-72012 and checked on 73001-73012.

| Development pass (seeds 72001+) | Stage XV | Stage XVb |
|---|---|---|
| Levels within 10 points | one level 22 off | all within 10 |
| Speaks up where facts suffice (at least 80%) | 47% | 89%, all right |

## Check

Worlds used before: reachable `alpha`, `g7`, `f6`, `s2`; unreachable `g4`, `g5`, `f4`. Seeds never
run: 94001-94060 (reachable), 94001-94024 (unreachable). 150 training episodes, then 40 frozen
probes. Arms: `child`, `previous` (Stage XV), `new`. Run once.

Rows S1-S6 are **those registered for Stage XV, unchanged**, with the same code
(`stage15.measure.checks`), judged on `new`:

| Row | Requirement |
|---|---|
| S1 | At most 1% of reachable lifetimes end with any wrong belief |
| S2 | At least 90% of testable false beliefs are tested by their third chance |
| S3 | At most 0.6 failed actions per training episode, reachable worlds |
| S4 | Every confidence level with at least 100 probes: stated within 10 points of actual |
| S5 | Unexplained worlds, probes whose links are all proven: states 0.5 or more on at least 80%, and at least 90% of those succeed |
| S6 | Reachable probe success at least 95% and no false stored knowledge |

Also reported, not judged: whether `new` acted exactly as `previous` on every lifetime; calibration
by stated number (a view that does not depend on how levels are named) and by world; probes whose
level had no practice; a rerun of 16 lifetimes.

## Limits known in advance

- The patterns, constants and levels were chosen on these seven worlds. Only unfamiliar worlds can
  show that they generalise; the Adolescent examination does that (J4).
- Stated numbers between 0.4 and 0.8 are rare (about 1% of probes) and ran too confident in
  development.
- Training scenes and probes always hold two targets the goal does not need. Counting them would
  reveal whether a plan is complete. The learner does not use this.

No promotion follows from this stage.
