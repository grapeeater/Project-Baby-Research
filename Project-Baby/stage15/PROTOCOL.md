# Stage XV protocol: belief testing and stated confidence

Source: `stage14/ADOLESCENT_HANDOFF.md`. Registered after feasibility on **used worlds** and before
any run on the final seeds. The owner chose on 2026-11-28 to keep the handoff's targets unchanged and
carry the expected gap, rather than lower a bar to match results.

## Learner (`learner.py`, frozen with this file)

The Child learner, changed in this way: among unproven believed prerequisites she challenges one at a
time, completing the others first; disputed beliefs before agreed ones, and agreed ones only until
her explanations have survived eight challenges in a row; one failed challenge per episode; an
ordinary failed action no longer makes her obey everything. Broader explanations count as dissent.
Confidence has four levels, each stated as a number learned from her own practice, adjusted for
scene size.

## Feasibility, on used worlds (raw runs in `dev/`, seven passes)

| | Target | Child | Stage XV |
|---|---|---|---|
| Lifetimes with a wrong belief | at most 1% | 0 of 48 | 0 of 48 |
| False belief tested by third chance | at least 90% | 99% | 98% |
| Failed actions per episode | at most 0.6 | 0.95 | 0.44 |
| Confidence within 10 points | each level | not measurable | 3 of 4 (the fourth: 39 probes) |
| Speaks up where facts suffice, unexplained worlds | at least 80% | 0% | **47%** (all right) |

The confidence rule was tuned repeatedly on these used worlds, so only the final seeds test it.

## Check

Worlds used before: reachable `alpha`, `g7`, `f6`, `s2`; unreachable `g4`, `g5`, `f4`. Seeds are new:
92001-92060 (reachable), 92001-92024 (unreachable). 150 training episodes, then 40 frozen probes.
Arms: `child` and `new`. Run once.

| Row | Requirement (judged on `new`) |
|---|---|
| S1 | At most 1% of reachable lifetimes end with any wrong belief |
| S2 | At least 90% of testable false beliefs are tested by their third chance |
| S3 | At most 0.6 failed actions per training episode, reachable worlds |
| S4 | Every confidence level with at least 100 probes: stated within 10 points of actual |
| S5 | Unexplained worlds, probes whose links are all proven: she states 0.5 or more on at least 80%, and at least 90% of those succeed |
| S6 | Reachable probe success at least 95% and no false stored knowledge (added before registration, to protect Child abilities) |

Also reported, not judged: success around a rule change for both arms (seeds 93001-93012), and a
rerun of 16 sampled lifetimes to confirm the records reproduce.

**S5 is expected to fail.** A failed row is reported and carried to the Adolescent examination (J4),
whose bar is not changed. No promotion follows from this stage.
