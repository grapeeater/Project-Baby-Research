# Project Baby: recommendations for Adolescent

Written 2026-11-28 by the audit session after the owner approved Child. **Recommendations for
discussion, not a protocol.** Nothing here is registered or implemented. Sonnet implements; the owner
approves each registration and every promotion. Start from the Child learner frozen at `54bf078` and
the limits in [PROMOTION.md](PROMOTION.md).

## What Adolescent should mean

Baby can do five things she cannot do today, each shown on worlds she has not seen:

1. **Reason over long chains.** Solve tasks of 16-30 actions as reliably as today's 6-10.
2. **Plan.** Choose between routes, avoid dead ends, and recover from a setback.
3. **Manage uncertainty.** Say how sure she is, be right about it, and test what she is unsure of.
4. **Adapt quickly.** Recover from an unannounced change in a handful of episodes.
5. **Keep knowledge across worlds.** Return to an old world without relearning, and reuse what transfers.

## Order of work

One ability per stage, each with its own small registered check, then one Adolescent examination on
fresh worlds. Four failed Child attempts each bundled a new ability with the exam; separate them.

| Stage | Aim | Why this order |
|---|---|---|
| XV | Belief testing and stated confidence | Open defect from Child; everything later rests on trustworthy beliefs |
| XVI | Faster adaptation | The Child fix made this worse; fix it before adding load |
| XVII | Long chains and planning | Needs new task generators, not a new learner theory |
| XVIII | Knowledge across worlds | Largest change; needs multi-world lifetimes |
| XIX | Adolescent examination | Fresh worlds, all gates, run once, independent audit |

Each stage: feasibility on used data first, then registration, then the build, as in Stage XIII.

## Stage XV: belief testing and confidence

**Problems, measured in the Child audit.**

- One failed action per episode switches her to obeying every belief above 0.5.
- The single challenge is usually spent on a true belief; the false one is then obeyed.
- A challenge with two believed prerequisites open proves nothing.
- Confidence is yes or no, and silence passes the gate.

**Recommended direction.** Smallest change first.

- Choose which belief to test by what it would settle: prefer the belief whose explanations disagree
  most, and test one unproven prerequisite at a time.
- Remove the drop to 0.5 after a failure. Keep a per-episode limit on spare actions spent.
- State confidence as a number, or three levels, per probe.

**Checks.**

| Measure | Target | Child today |
|---|---|---|
| Reachable lifetimes ending with any wrong belief | at most 1 in 100, on at least 200 unseen seeds over at least 4 worlds | 1 in 64 on `g7` |
| A false belief that is testable in training is tested by its third chance | at least 90% | 0 of 10 in `g7` 90012 |
| Failed actions per training episode | at most 0.6 | 0.75-1.03 |
| Stated confidence against outcome, in each confidence band | within 10 points | not measurable (yes or no) |
| Unreachable worlds: confident on probes whose links are all proven facts | at least 80% of such probes, at least 90% right | 0% confident |

The last row makes silence fail: where she holds the facts, she must say so.

## Stage XVI: faster adaptation

**Problem.** Success in the first 30 episodes after a change fell from 74.7% to 50.2%.

**Recommended direction.** After a surprise, relearn the affected choices before spending actions on
belief tests; a changed law does not change prerequisites in these worlds, and she can learn that.

| Measure | Target | Child today |
|---|---|---|
| Affected success, first 30 episodes after a change, reachable worlds | at least 75% | 50.2% |
| Affected episodes needed to reach 90% (rolling 10) | at most 15 | not measured |
| Late affected success | at least 95% | 93.3% |
| First affected episode when a known law returns | at least 85% | not measured; first-three success is 95.5% |
| Unaffected probes after the change | at least 95% | 100% |

## Stage XVII: long chains and planning

Keep `stage11/env.py`'s interface and add the least that makes planning necessary. All text, all
local CPU.

| Addition | What it tests |
|---|---|
| Larger scenes: 8-12 targets, chains 5-8 deep, shortest solutions 16-30 actions | long-horizon reasoning |
| Alternative prerequisites ("any one of these") with routes of different length | choosing a route |
| A shared action budget where a wrong order makes the goal unreachable | avoiding dead ends |
| A setback: one finished target is reset mid-episode, unannounced | recovery |
| One attribute hidden until a paid "look" action | deciding when information is worth its cost |

Introduce them one at a time in development; the examination may combine them.

| Measure | Target |
|---|---|
| Unseen long tasks (16 or more actions), reachable worlds | at least 85% pooled, at least 75% per world |
| Drop from short to long tasks | at most 10 points |
| Shortest valid route chosen when two exist | at least 80% |
| Actions used on solved tasks | at most 1.15 times the shortest solution |
| Dead-end tasks solved | at least 85%, and above the Child learner with the lower bound over 0 |
| Recovery after a setback, where still feasible | at least 80% |
| Paid looks: bought when the outcome depends on it / when it does not | at least 90% / at most 10% |
| Decision time | report; no step over 1 second |

The Child learner, unchanged, is the control for every row. Run it first: any row it already passes
is not a planning test and should be dropped or hardened before registration.

## Stage XVIII: knowledge across worlds

**Design.** A lifetime visits several worlds in sequence, unannounced, for example A, B, C, A, then D
which shares A's prerequisite rule with a new choice rule. No world label is given.

| Measure | Target |
|---|---|
| Return to A: frozen probes before any new practice | within 5 points of the score when she left, and at least 90% |
| Return to A: first 10 episodes | at least 90% |
| Episodes to reach 90% in D, against a learner new to D | at most half, lower bound of the saving over 25% |
| A's probes after learning B and C | drop of at most 3 points |
| Knowledge from the wrong world acted on after the first 5 episodes in a world | under 2% of actions |
| False stored knowledge, any world | zero |
| Peak learned memory, all worlds together | under 16,000,000 bytes |

A control with memory wiped at each world switch sets the baseline for savings.

## Stage XIX: the Adolescent examination

Proposed gates, to be feasibility-checked and then frozen before fresh worlds exist. Thresholds are
starting points taken from the stage targets above.

| Gate | Requirement |
|---|---|
| J1 Breadth | At least 6 fresh families pass a mechanical novelty check; at least 3 distinct new rule forms among the reachable ones |
| J2 Long-horizon competence | Stage XVII long-task targets |
| J3 Planning | Route, dead-end, setback and paid-look targets, each above the Child control |
| J4 Calibrated uncertainty | Stage XV confidence targets, including the no-silence row |
| J5 Sound beliefs | Stage XV wrong-belief and tested-by-third-chance targets, on the fresh worlds |
| J6 Adaptation | Stage XVI targets |
| J7 Persistence | Stage XVIII return, transfer and interference targets |
| J8 Preserved abilities | Child probes at least 95% on `alpha`, `beta`, `toddler`, `s2`, `g2`, `g7` |
| J9 Honest knowledge and integrity | Zero false stored knowledge; controls valid; independent replay; all tests; memory ceiling; independent audit |

## Process changes (from four audits)

- **Check novelty by machine before the final run.** A script compares each fresh rule, as a set of
  pairs, with every rule used families can produce and reports only "repeat" or "new", so the
  implementer still never reads the worlds. Replace repeats before freezing. Half of `g1`-`g8` were repeats.
- **Count forms, not families**, in any breadth gate.
- **Archive the authors' instructions** and each author's output hash.
- **Save raw development results.** Two stages' development claims could not be checked.
- **No learner edits once fresh worlds are on disk.** Freeze the learner in the registration commit.
- **Run the previous learner on every condition**, not only `stable`, so the cost of a change is in the record.
- **Write gates that silence or a lucky draw cannot pass**: require a minimum rate of confident
  answers, and at least 24 final lifetimes per world where a rare fault matters.
- **Report unseen-seed fault rates** for any defect a stage claims to fix.

## Out of scope for Adolescent, worth recording

- A wider prerequisite language (three or more conditions would reach `g4`, `g5`, `f2`, `f4`, `f5`).
- Learning the choice language instead of hand-building it.
- Rules that fall outside signed sums altogether (`g6`).

These limit how broad "reachable" is. They are better kept for Mature unless Stage XVII's fresh
worlds show them blocking the planning tests.

## Constraints

Text only. Local CPU. No paid computing. No new infrastructure beyond task generators and a
multi-world lifetime loop. Final examination under two hours of wall time. 16 MB learned-memory
ceiling until evidence supports a change.
