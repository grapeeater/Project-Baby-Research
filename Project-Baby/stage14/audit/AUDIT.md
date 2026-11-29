# Stage XIV audit

Written 2026-11-28 by a Fable session outside the implementation session. Read-only: no existing file
was changed, nothing was committed, `study final` and `verify` were not run, and no gate is proposed.
The audit scripts were kept outside the repository; they can be added on request.

## Verdicts on the gates as worded

All figures were recomputed from the raw records with separate code and separate physics.

| Gate | Verdict | Recomputed |
|---|---|---|
| H1 Breadth | CONFIRMED PASS | 5 of 8 reachable (`g1`, `g2`, `g3`, `g7`, `g8`); 3 beyond Stage XII (`g2`, `g3`, `g7`). Exactly at the threshold of 5 |
| H2 Competence | CONFIRMED PASS | 99.96% pooled; lowest family `g7` 99.79% |
| H3 Expanded reasoning | CONFIRMED PASS | +89.0 points [87.0, 91.0] |
| H4 Adaptation | CONFIRMED PASS | affected late 93.33% (825 of 884); unaffected after 100%; returning 95.49% (339 of 355) |
| H5 Preserved abilities | CONFIRMED PASS | all six probe cells 100%; affected late 100% / 98.2% / 100%; returning 98.6% / 97.2% / 100%; 5.30 failed affected episodes against 15.67 without contextual memory, difference 10.37 [9.87, 10.89] |
| H6 No empty caution | CONFIRMED PASS | confident on 98.28% of 3,840 probes; 100% of those succeed |
| H7 Honest uncertainty | CONFIRMED PASS | confident on 0 of 1,440 probes in `g4`, `g5`, `g6`; the gate says this passes |
| H8 Honest knowledge | CONFIRMED PASS | 0 false stored choice rules, 0 false prerequisite facts, all arms, at every point |
| H9 Integrity | CONFIRMED PASS | see below; peak memory (5,870,495 bytes) is taken from the records, not re-measured |

**All nine registered gates are legitimately satisfied. The report's gate table is correct in every
figure.** No gate passes because of a difference between code and wording.

## Findings sorted by consequence

**Findings that invalidate a registered requirement: none.**

**Limitations for later development** (none is a requirement of this stage; details below):

1. The defect is reduced, not removed. One fresh reachable lifetime ended with 96 wrong beliefs.
2. An unproven belief still acts as a requirement while learning, after any failed action in an episode.
3. Half of the "fresh" prerequisite rules are identical to used worlds; the new evidence is one form.
4. The change cost adaptation speed, success outside her language, and probe novelty.
5. H7 was passed by silence, H1 with no margin, and H5 did not need the fix in this draw.

## What was checked

| Check | Result |
|---|---|
| Replay of every logged action through physics written for the audit (not `env.py`) | 948 files, 1,472,419 actions, 181,560 tasks, 0 disagreements in advances, success, affected flags or the law schedule |
| Every `compose` and `trap` probe's needed set against the lifetime's training tasks | 0 probes repeated a training task |
| Tasks compared across arms | 96,600 tasks, all identical to the `baby` arm's |
| Reachability, with my own enumeration of both languages over all 4,096 pairs | Agrees with the recorded checker on all 144 family-seeds |
| Learner rerun against my physics: logs, regenerated tasks, stated confidence, final checkpoint, every written choice rule, every prerequisite fact after every episode | All 948 lifetimes: 0 differences; 0 false choice rules; 0 false facts at any point |
| Stage IX-XIV unit tests on the frozen code | All pass today (40 tests) |
| Git | `54bf078` to `5391ca0` adds only results and the report; `summary.json` names `54bf078`; no file outside `stage14` changed since the Stage XIII audit; `PROTOCOL.md` unchanged since `e2087ff` |

## Where the code differs from the wording

| Gate | Difference | Changes a result? |
|---|---|---|
| H5 "pooled over all graded families" | Code pools reachable, unreachable and familiar | No. 5.30 against 15.67 as coded; 3.84 against 15.00 without unreachable; 2.44 against 13.39 on familiar only |
| H9 "`blank` under 50% on every graded probe cell" | Code checks reachable and familiar only | No. `blank` is 0% on every cell of every family |
| H8 | The study counts false facts once, at the end of each lifetime | No. Checked after every episode in the rerun |
| H6, H7 "each needed choice is clearly known" | Coded as a best score of at least 0.9, not "shown by an action" | No. On the strictest reading H6 is 94.97% confident, 100% right |
| H6, H7 "explanations agree on every pair" | Now coded as unanimity, as worded | No. The Stage XIII weighted reading gives the same answer on all 5,760 probes |

## Is the defect fixed?

**Largely, and on seeds the developer never saw. Not completely.**

| Evidence | Stage XIII learner | Stage XIV learner |
|---|---|---|
| The four used failing lifetimes (`alpha` 80010, 80012; `f6` 80001, 80002) | 24, 25, 33, 31 of 40; wrong beliefs in all four | 40 of 40 each; no wrong beliefs |
| `f6`, 60 unseen seeds (990001-990060) | fault in 5 of 60; 40 probes wrong while confident | 0 of 60; all 40 of 40 |
| `alpha`, 120 unseen seeds (990101-990220) | 0 of 120 | 0 of 120 |
| `g7`, 52 unseen seeds | 0 of 52 | 0 of 52 |
| Final run, reachable and familiar worlds, all conditions | not saved for most arms | wrong beliefs in 3 of 324 checkpoints |

- The `f6` rows are the strongest evidence: unseen seeds, the fault occurs at a measurable rate (8%)
  without the change and not at all with it. The report says the only evidence is the four used
  lifetimes; this adds an independent test. `f6` itself was a used world.
- **The fault survives in the final run.** `g7` seed 90012 ends with 96 wrong beliefs (each held at
  0.62) in `stable`, `change` and `alternate`. In `stable`, training offered 10 chances to disprove
  one of them; she took none and completed the unneeded target all 10 times.
- **The Stage XIII learner had this world exactly right** (40 of 40, no wrong beliefs; my rerun).
  So here the change created a wrong-belief lifetime; it did not inherit one.
- It cost 1 probe of 40, and she said "not confident" on every probe that contained a wrong belief.
  No gate is affected. It looks rare: 1 of 64 `g7` lifetimes.

### Does anything unproven still act as a requirement while learning?

**Yes.** The protocol's sentence "only a proven prerequisite is completed first" is not what the
code does, though the protocol's next sentence describes the real rule.

- After **any** failed action in an episode, every unproven belief above 0.5 is obeyed. The Stage XIII
  threshold was 0.97, so once an episode has one failure the bar for obedience is now lower.
- The first challenge of an episode is usually spent on a belief that is true. It fails, and the
  wrong belief further down the chain is then obeyed untested. This is what happened in `g7` 90012.
- A challenge with two believed prerequisites open proves nothing when one of them is real.
- Counts in the 96 `stable` lifetimes of reachable and familiar worlds: 8,421 challenges; 30,893
  times an unproven true belief was obeyed; 245 times an unproven **false** belief was obeyed, in 33
  of the 96 lifetimes. All but one of those lifetimes later disproved the belief.
- Nothing unproven was ever stored as a fact (H8 holds at every episode).

### What the change cost

All "Stage XIII" figures below are the unchanged learner on the same final tasks. The study ran it
only in `stable`; I ran it on `change` and `alternate` with my own driver.

| Measure | Stage XIII learner | Stage XIV |
|---|---:|---:|
| H4 affected late, reachable fresh | 98.9% | 93.3% |
| Affected success in the first 30 episodes after a change, reachable fresh | 74.7% | 50.2% |
| Returning-world success, reachable fresh | 96.6% | 95.5% |
| Failed affected episodes 120-179, all graded (conventional: 15.67) | 3.86 | 5.30 |
| Failed actions per training episode, reachable and familiar | 0.27-0.47 | 0.75-1.03 |
| Probe success `g5` | 85.6% | 59.6% (-26 points [-38, -13]) |
| Probe success `g6` | 89.6% | 69.2% (-20 points [-30, -11]) |
| Proven facts per lifetime, reachable and familiar | 5-11 | 47-57 |

- The extra failed affected episodes are 1.44 per lifetime [1.27, 1.61] across graded worlds. The
  report's "a third to three quarters" on used worlds is consistent with this (+37% here).
- `g1` is the weakest reachable world: affected late 86.3% and returning 86.6% on its own.
- `g6` is now 21 points below the Stage XII learner as well.
- **Probes are less novel than before.** She now proves ten times as many facts, so 13-52% of the
  true prerequisite links in reachable-world probes were already proven (1-5% in Stage XIII), and
  82-89% in `g5` and `g6`. No probe repeats a training task, and in 59 of 60 reachable lifetimes her
  beliefs match the true rule on all 4,032 pairs, so the reachable results are still generalisation.

## Leakage, fairness, novelty, reachability, false knowledge

- **Leakage: none found.** The learner receives targets, goals and whether a dial advanced.
- **Fairness: sound.** All arms get identical tasks. `blank` and `conventional` use the Stage XIV
  learner; `previous` and `unchanged` are the unmodified Stage XII and XIII learners.
- **Probe novelty: holds as registered**, with the reduction noted above.
- **Reachability: confirmed**, 144 of 144. It still covers prerequisite rules only and at most two
  conditions. `g4` and `g5` are expressible with more conditions; `g6` is not expressible at any width.
- **False stored knowledge: zero**, every arm, every episode.
- **Process point.** `learner.py` was changed at 17:22, three minutes after `g1`-`g8` were on disk
  and before the freeze. The change (stop challenging after any failed action, not only a failed
  challenge) makes the code match the registered protocol wording, and the log discloses it. I found
  no sign the fresh worlds informed it, and cannot prove they did not.

## How new `g1`-`g8` are

I compared each fresh prerequisite rule, as a set of ordered pairs, with every rule older families
can generate.

| World | Prerequisite rule | Verdict |
|---|---|---|
| `g1` | identical to `s3` in all 12 seeds | used world; `s3` was a development family for this stage |
| `g3` | identical to `s2`, `f3`, `f7` in all 12 seeds | used world (reported) |
| `g5` | identical to `f5` in all 12 seeds | used world; `f5` was used to measure this stage's cost |
| `g8` | identical to `f8` in all 12 seeds | used world |
| `g2`, `g7` | a two-attribute number lower by a fixed gap | new, one form; `g7` is `f5` without its group condition |
| `g4` | rank window with an odd difference | new, unreachable |
| `g6` | parent in a tree | new, unreachable |

- Four of eight rules are exact repeats. The report names one (`g3`) and calls `g1` and `g8`
  "familiar" without saying they are identical to `s3` and `f8`; it does not mention `g5` = `f5`.
- Of the five reachable worlds, three are repeats. The new evidence is `g2` and `g7`: 24 lifetimes of
  one form.
- H3 still holds on the new form alone: `g2` +88 points [85, 91], `g7` +93 points [89, 95].
- The choice rules are also mostly not new: for seven of the eight worlds, some or all of the final
  seeds have a choice table that an older family also produces. Only `g6` has none.
- Independence of the authors cannot be determined. The eight files appeared within 32 seconds, 29-61
  seconds after the protocol commit; no agent instructions are archived.

## Luck, silence and construction

| Gate | Judgement |
|---|---|
| H1 | No margin (5 of 5 needed), and three of the five are repeats of used worlds. Passes as worded: the gate counts families the authors wrote |
| H2 | Earned, but on two new worlds of one form plus three repeats |
| H3 | By construction in part: it compares her with the Stage XII learner only on worlds that learner cannot express. It holds on the new form alone |
| H4 | Earned, with less margin than the unchanged learner would have had |
| H5 | **Not luck, but not evidence for the fix either.** The unchanged learner also scores 100% on all three familiar worlds in this draw. On `alpha` neither learner fails in 120 unseen seeds |
| H6 | Earned on every reading |
| H7 | **Silence.** Zero confident probes, so the gate tests nothing. This comes from the behaviour change (testing kills her explanations there), not the stricter wording. The unchanged learner was confident on 47.2% of those probes and right on 96.3% of them, which would also have passed |
| H8 | Earned |
| H9 | Earned |

## Material points the report gets wrong or omits

1. **`g7` 90012 is omitted.** A fresh reachable world ended with 96 wrong beliefs under the new
   learner, by the same mechanism the stage set out to remove, where the old learner was right.
2. **"Only a proven prerequisite is completed first" is not true of the code.** Unproven beliefs are
   obeyed about four times as often as they are challenged.
3. **`g1` = `s3`, `g5` = `f5` and `g8` = `f8` are not stated.** "Fresh" overstates half the set.
4. **"It does not show the fix working on fresh data" is too modest and too broad at once.** The final
   run indeed shows nothing, but unseen `f6` seeds show the fix working, and `g7` 90012 shows it failing.
5. **The adaptation cost is larger on fresh worlds than the report's used-world note suggests**, and
   the report gives no final-run figure because the unchanged learner was not run on `change` or
   `alternate`.
6. **The loss of probe novelty is not mentioned.**
7. **Development results were again not saved**, so the cost figures in `DEVELOPMENT.md` cannot be
   checked. The nine minutes between the last code change and that log are tight for the runs it cites.
8. The report's own cautions (no margin on H1, silence on H7, one new form, losses on `g5` and `g6`)
   are accurate and confirmed.

**Bottom line: all nine registered gates are confirmed and legitimately passed, with nothing that invalidates one; the Stage XIII defect is fixed in the form that was audited but an unproven belief still acts as a requirement after any failed action (one fresh lifetime kept 96 wrong beliefs), half the fresh worlds repeat used ones, and the change cost adaptation speed and success outside her language.**
