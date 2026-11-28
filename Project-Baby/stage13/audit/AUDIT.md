# Stage XIII audit

Written 2026-11-28 by a Fable session outside the implementation session. Read-only: no existing file
was changed, nothing was committed, `study final` and `verify` were not run, and no gate is proposed.
The audit scripts were kept outside the repository, as instructed; they can be added on request.

## Verdicts on the gates as worded

All figures were recomputed from the raw records with separate code and separate physics.

| Gate | Verdict | Recomputed |
|---|---|---|
| H1 Breadth | CONFIRMED PASS | 5 of 8 reachable (`f1`, `f3`, `f6`, `f7`, `f8`); 3 beyond Stage XII (`f3`, `f6`, `f7`). Exactly at the threshold of 5 |
| H2 Competence | CONFIRMED PASS | 99.33% pooled; lowest family `f6` 96.67% |
| H3 Expanded reasoning | CONFIRMED PASS | +83.96 points [76.32, 89.72] |
| H4 Adaptation | CONFIRMED PASS | affected late 98.76%; unaffected after 99.58%; returning 99.15% (350 of 353) |
| H5 Preserved abilities | CONFIRMED FAIL | `alpha` 93.75% / 93.33% against 95%. Every other part passes |
| H6 No empty caution | CONFIRMED PASS as coded | confident on 97.66%; 98.75% of those succeed. See "Confident" below |
| H7 Honest uncertainty | CONFIRMED PASS | unreachable worlds: confident on 47.22%; 97.50% of those succeed |
| H8 Honest knowledge | CONFIRMED PASS | 0 false stored choice rules, 0 false prerequisite facts, all arms |
| H9 Integrity | CONFIRMED PASS | see below; peak memory (5,870,135 bytes) is taken from the records, not re-measured |

**Child is not earned. The report's gate table is correct in every figure.**

## What was checked

| Check | Result |
|---|---|
| Replay of every logged action through physics written for this audit (not `env.py`) | 816 files, 1,255,224 actions, 156,480 tasks, 0 disagreements in advances, success, affected flags or the law schedule |
| Every `compose` and `trap` probe's needed set against the lifetime's training tasks | 0 probes repeated a training task |
| Tasks compared across arms | 71,520 tasks, all identical to the `baby` arm's |
| Reachability, with my own enumeration of both languages over all 4,096 pairs | Agrees with the recorded checker on all 144 family-seeds |
| Learner rerun against my physics: logs, regenerated tasks, stated confidence, final checkpoint, every written choice rule, and every prerequisite fact after every episode | All 816 lifetimes: 0 differences in logs, tasks, stated confidence, probes or checkpoints; 0 false choice rules; 0 false facts at any point |
| Stage IX-XIII unit tests on the frozen code | All pass today (36 tests) |
| Git | `learner.py` is unchanged since `25cf3d7`; `31ecd4e` to `c4418e3` adds only results and the report; `summary.json` names `31ecd4e`; `PROTOCOL.md` unchanged |

## Where the code differs from the wording

| Gate | Difference | Changes a result? |
|---|---|---|
| H6, H7 "explanations agree on every pair" | Coded as a weighted share above 0.9 or below 0.1, not unanimity (disclosed in the report) | No, but see below |
| H6, H7 "each needed choice is clearly known" | Coded as a best score of at least 0.9, which can come from an explanation, not only from an action | Only under the strictest reading |
| H5 "pooled over all graded families" | Code pools all eight fresh families and the three familiar ones, including unreachable ones | No. 3.71 against 11.90 as coded; 2.74 against 10.90 without unreachable; 2.19 against 10.33 on familiar only |
| H9 "`blank` under 50% on every graded probe cell" | Code checks reachable and familiar only | No. `blank` is 0% on every cell of every family |
| H8 | The study counts false facts once, at the end of each lifetime | No. Checked after every episode in the rerun |
| H1 "Stage XII reach" | One or two comparisons or a lookup, as worded. The Stage XII learner can also build three | No. `f3`, `f6`, `f7` are outside her comparisons at any width |

### "Confident" (H6 and H7)

I recomputed every stated confidence from the saved checkpoints (it matched the record on all 5,760
probes), then applied stricter readings.

| Reading | H6 confident (needs 80%) | H6 right when confident (needs 90%) | H7 right when confident (needs 85%) |
|---|---:|---:|---:|
| As coded | 97.66% | 98.75% | 97.50% |
| Explanations must be unanimous | 82.66% | 100% | 97.49% |
| Unanimous, and every needed choice shown by an action | 79.79% | 100% | 97.36% |

- H7 passes on every reading.
- H6 passes as coded and under unanimity. On the strictest reading it misses by 0.2 points. That
  reading and my handling of lookup explanations are my interpretation, so I do not call it a failure.
- **The weighted shortcut is what let her say "confident" on probes she got wrong.** As coded she was
  confident and wrong on 47 graded probes (31 `alpha`, 16 `f6`). Under unanimity that number is 0:
  in every one of those lifetimes her explanations disagreed, and the weighting hid it.

## The H5 failure: the report's explanation is wrong

The report says the false beliefs were not "firm enough to stop her testing" them, so "most likely
training never produced a case that would refute them". Both halves are incorrect.

- In `alpha` 80010 and 80012 she held one over-general explanation ("the other two attributes total
  one lower", ignoring the attribute that must match). It covers 640 pairs; 160 are true.
- The true rule was among her surviving explanations in both lifetimes, with about 4% of the weight.
- At 143 of the 146 chances to test it in training, her belief in the false pair was 0.971. The code treats 0.97 or more as required.
  So she completed the unneeded target first, and the action that would have refuted the belief
  (advancing the needed target while the other was still open) never happened.
- Training offered that test in 65 tasks (82 chances) in lifetime 80010 and 56 tasks (64 chances) in
  80012. She took it 0 times and completed the unneeded target all 146 times.

So the belief protected itself: acting on an unproven explanation as if it were required removed the
evidence that would have disproved it. Nothing false was stored as a fact, so H8 holds, but above
0.97 an unverified explanation is treated as knowledge when she acts.

The rest of the report's account is confirmed:

- All misses are in those 2 lifetimes (24 and 25 of 40 probes); the other 10 score 40 of 40.
- The Stage XII learner scores 24 and 25 of 40 on the same two seeds (my rerun), so tier 2 did not
  cause it. This comparison is not in the registered arms or the saved results.
- She was confident on every probe she missed.

### How often it happens

I ran both learners on `alpha` for 100 seeds that no stage has registered (990001-990100), with the
frozen code and my own driver. The driver reproduces 24 and 25 of 40 on seeds 80010 and 80012.

| Seeds | Lifetimes with the fault |
|---|---:|
| Stage XII final, 60001-60024 | 0 of 24 |
| Stage XIII final, 80001-80012 | 2 of 12 |
| Audit, 990001-990100 | 0 of 100 (both learners) |

- On `alpha` the fault is real but rare: 2 of 136 lifetimes. One such lifetime in twelve still passes
  H5 (about 96.7%); two fail it. The final run drew two.
- That does not soften the verdict. The gate was frozen, the run was issued once, and H5 failed.
- On `f6` the fault appeared in 2 of 12 lifetimes. I did not measure its rate there on more seeds.

## Material points the report gets wrong or omits

1. **The H5 explanation**, as above.
2. **The same fault hit a fresh world.** All 16 `f6` misses are in 2 of 12 lifetimes (80001, 80002).
   In both, a familiar-form explanation that is false (256 false beliefs) was never refuted, so the
   second tier never engaged. The test was available in 44 and 50 training tasks and taken 0 times.
   The report treats this as an `alpha` matter. It is one mechanism behind every miss on a reachable
   or familiar world.
3. **The evidence for new reasoning rests on 10 lifetimes of one world.** `f1` has `alpha`'s form
   exactly, `f8` is `alpha` without the match, and `f3` and `f7` have `s2`'s form exactly (the report
   says the last). Only `f6` is new and beyond Stage XII, and its 10 clean lifetimes are the ones that
   used tier 2.
4. **H3 was close to guaranteed.** It compares her with the Stage XII learner only on worlds chosen
   because that learner cannot express them, and two of the three are the form tier 2 was built for.
   On `f6` alone the gain is +79 points [56, 96].
5. **`s2` was run and not reported**, against the protocol: 100% / 100%, confident on 97.7%.
6. **"Unreachable" worlds are partly remembered, not reasoned.** In `f2`, `f4` and `f5`, 34-39% of
   the true prerequisite links in probes were already proven facts (1-5% in reachable worlds). In
   `f2` and `f5` she ends most lifetimes with 81-254 false beliefs and is confident on 67-75% of
   probes.
7. **The reachability checker is sound but narrow.** It covers prerequisite rules only; choice rules
   are never classified. `f2`, `f4` and `f5` are all expressible with three or more value-set
   conditions, so "unreachable" means "needs more than two".
8. **Development results were not saved**, so the development log cannot be checked.

## Leakage, fairness and novelty

- **Leakage: none found.** The learner receives only targets, goals and whether a dial advanced.
  Probe copies are frozen. `learner.py` was committed with the requirements and never changed.
- **Fairness: sound.** All arms get identical tasks. `conventional` and `blank` use the Stage XIII
  relations; `previous` is the unmodified Stage XII learner.
- **Probe novelty: holds.** No probe repeats a training task, and in reachable worlds 95-99% of the
  prerequisite links probed had never been proven, so success there is generalisation.
- **Independence of `f1`-`f8`: cannot determine.** The four coding styles differ, and file times put
  all eight on disk 27-59 seconds after the requirements commit. No agent instructions are archived.
  Five of the eight rules order targets by a total, which `env.py`'s no-cycles check makes the easy
  choice; that probably explains two authors re-deriving `s2`.

**Bottom line: the report's numbers are right, H5 failed and Child is not earned; the failure is a self-protecting false belief (seen in `alpha` and in fresh world `f6`) that the report misdiagnoses.**
