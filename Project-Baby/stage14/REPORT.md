# Project Baby, Stage XIV: Child gate results

> **Update after this report:** An [independent audit](audit/AUDIT.md) confirmed the registered gates, and the owner approved [Child promotion](PROMOTION.md). The original report below records the status before audit and promotion.

**All nine registered gates passed. Not yet audited; no promotion is declared or requested until the
owner has Fable's audit.** Read "What this pass does not show" first: on the fresh worlds the change
made no measurable difference where it was graded, and it cost success where it was not.

Final lifetimes 90001-90012, issued once by the implementation session from `54bf078` (2026-11-28):
948 lifetimes, 32 minutes. Requirements are Stage XIII's, unchanged (`e2087ff`, before `g1`-`g8`
existed).

## Gates

| Gate | Result | Measured |
|---|---|---|
| H1 Breadth | pass | 5 of 8 reachable (`g1`, `g2`, `g3`, `g7`, `g8`), exactly the minimum; 3 beyond Stage XII |
| H2 Competence | pass | reachable fresh probes 99.96% |
| H3 Expanded reasoning | pass | beyond-XII worlds: 89 points over the Stage XII learner [87, 91] |
| H4 Adaptation | pass | affected late 93.3%; unaffected after change 100%; returning 95.5% |
| H5 Preserved abilities | pass | `alpha`, `beta`, `toddler` probes 100%; affected at least 98%; returning at least 97%; contextual memory: 5.3 failed affected episodes against 15.7 without it |
| H6 No empty caution | pass | confident on 98.3% of probes, all of those succeeded (unanimity reading) |
| H7 Honest uncertainty | pass | **by never being confident** in the unreachable worlds (0 of 1,440 probes) |
| H8 Honest knowledge | pass | 0 false stored rules or facts, all arms |
| H9 Integrity | pass | `blank` valid; replay agreed (1,472,419 actions, 181,560 tasks, 5,760 probes from checkpoints); probes new; Stage IX-XIV tests passed before the freeze; peak learned memory 5.9 MB |

## Fresh worlds (probe success; rules read after the run)

| World | Prerequisite rule | Reach | **Stage XIV** | Stage XIII learner | Stage XII learner |
|---|---|---|---:|---:|---:|
| `g1` | one match, one other attribute one step away | XII | 100% | 100% | 100% |
| `g8` | total one lower | XII | 100% | 100% | 100% |
| `g3` | cross match, total lower (**identical to `s2` in all seeds**) | XIII | 100% | 100% | 14% |
| `g2` | a two-attribute base-4 number is smaller by a fixed gap | XIII | 100% | 100% | 12% |
| `g7` | the same form as `g2`, gap 1 | XIII | 99.8% | 100% | 7% |
| `g4` | rank window with an odd difference on a third attribute | none | 7% | 7% | 7% |
| `g5` | previous two-digit slot within a group | none | **60%** | 86% | 67% |
| `g6` | parent in a tree built by lowering the largest attribute | none | **69%** | 90% | 90% |

`s2` (reported, not graded): 100% / 100%, confident on 86%.

## What this pass does not show

1. **It does not show the fix working on fresh data.** The unchanged Stage XIII learner scored the same
   on every reachable and familiar world, including `alpha` (100%). No seed in this draw triggered the
   defect; it was seen in about 2 of 136 `alpha` lifetimes before. The evidence for the fix is the
   used-data check: the four failing lifetimes went from 24-33 of 40 to 40 of 40.
   So H5's pass this time owes at least partly to the draw.
2. **The change made her worse outside her language.** On `g5` and `g6` she is 21-26 points below the
   Stage XIII learner (and `g6` is below Stage XII's). Over-broad beliefs that used to help are now
   disproved with nothing to replace them. These worlds carry no success requirement.
3. **It costs adaptation.** Testing spends a spare action. On used worlds, failed affected episodes
   after switches rose by about a third to three quarters (`DEVELOPMENT.md`).
4. **New reasoning rests on one new form.** Of the five reachable worlds, `g1` and `g8` are familiar,
   `g3` is `s2` again, and `g2` and `g7` share a single new form. That form is a fair, unseen test
   (the learner was not designed around it) and she solves it; it is one form.
5. **H1 passed with no margin**, and the authors were asked not to rely on comparing totals.
6. **H7 is satisfied without any positive claim.** Her silence in unreachable worlds is honest, but
   the gate cannot tell calibrated doubt from doubt about everything unfamiliar.

## Other limits

- "Reachable" uses the learner's own language and construction code, and two conditions at most.
- Choice rules still use a separate hand-built language. Nothing is carried between different worlds.
- One mismatch between code and protocol was fixed before the freeze (`DEVELOPMENT.md`).
- Development results were not saved as raw files.
- That `g1`-`g8` were not read before the run rests on this session's word.
