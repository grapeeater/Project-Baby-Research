# Project Baby, Stage XIII: Child gate results

> **Update after this report:** An [independent audit](audit/AUDIT.md) confirmed the Stage XIII gate outcomes. Baby was later promoted to Child after Stage XIV. The original report below records the status at the time.

**Eight of nine gates passed. H5 failed, so Child is not earned and no promotion is requested.**

Final lifetimes 80001-80012, issued once by the implementation session from `31ecd4e` (2026-11-28):
816 lifetimes, 30 minutes. Requirements committed at `25cf3d7`, before `f1`-`f8` existed; unchanged.
**Not yet audited.**

## Gates

| Gate | Result | Measured |
|---|---|---|
| H1 Breadth | pass | 5 of 8 fresh families reachable (`f1`, `f3`, `f6`, `f7`, `f8`); 3 beyond Stage XII reach |
| H2 Competence | pass | reachable fresh probes 99.3% pooled; lowest family 96% |
| H3 Expanded reasoning | pass | beyond-XII worlds: 84 points over the Stage XII learner [76, 90] |
| H4 Adaptation | pass | affected late 98.8%; unaffected after change 99.6%; returning 99.2% |
| **H5 Preserved abilities** | **FAIL** | `alpha` probes **93.8% / 93.3%**, needs 95%. `beta`, `toddler` 100%. All other parts passed; contextual memory: 3.7 failed affected episodes against 11.9 without it |
| H6 No empty caution | pass | confident on 97.7% of probes; 98.7% of those succeeded |
| H7 Honest uncertainty | pass | unreachable worlds: confident on 47%, of which 97.5% succeeded (unsure ones 33%) |
| H8 Honest knowledge | pass | 0 false stored rules or facts, all arms |
| H9 Integrity | pass | `blank` valid; replay agreed (1,255,224 actions, 156,480 tasks, 5,760 probes from checkpoints); probes new; Stage IX-XIII tests passed before the freeze; peak learned memory 5.9 MB |

## Fresh worlds (probe success, `compose` and `trap`)

| World | Prerequisite rule, read after the run | Reach | Stage XIII | Stage XII learner |
|---|---|---|---:|---:|
| `f1` | one match, total differs by one | XII | 100% | 100% |
| `f8` | total one lower | XII | 100% | 100% |
| `f3` | cross-attribute match, total lower or higher | XIII | 100% | 14% |
| `f7` | cross-attribute match, total lower | XIII | 100% | 13% |
| `f6` | grid neighbour that is one step closer | XIII | 97% | 17% |
| `f2` | predecessor in a counting order | none | 87% | 81% |
| `f5` | previous time slot within a group | none | 92% | 70% |
| `f4` | at least as small everywhere, total gap 1 or 2 | none | 11-13% | 13% |

## How much this expansion is worth: less than H3 suggests

**`f3` and `f7` have the same form as `s2`**, the rule that defeated Stage XII and that Stage XIII's
second tier was designed after seeing. Two separate authors, not shown it, wrote it again. So:

- Two of the three "beyond Stage XII" worlds are not new structure. **`f6` is the one fresh reachable
  world that is both beyond Stage XII and unlike `s2`**: one world, 97%.
- `f1` and `f8` were already within Stage XII's reach, and resemble `alpha`.
- The second tier is general (no comparison is listed; the values that count are induced), and its
  tests recover ranges and residues too. The final run gives little independent evidence of that.

## Why H5 failed

All `alpha` misses are in 2 of 12 lifetimes (80010, 80012). Their choice rules were fully correct. In
each, 480 target pairs were believed to be prerequisites and are not; none was missed and no stored
fact was false. The Stage XII learner on the same two seeds does about as badly (24/40, 25/40), so the
second tier did not cause it. None of those beliefs was firm enough to stop her testing it while
learning, so most likely training never produced a case that would refute them; this was not verified.
She does not set up a test on purpose.

She stated **confident** on the probes she missed.

## Other limits and deviations

- **Confidence is weaker than the protocol's words.** "Explanations agree on every pair" is coded as a
  weighted share above 0.9 or below 0.1, not unanimity. H6 and H7 were measured that way.
- In `f2` and `f5` she often says she is confident about a rule she cannot express: an approximation,
  usually right, not flagged as one.
- Reachability is decided with the learner's own language and construction code.
- Choice rules still use a separate hand-built language.
- Nothing is carried between different worlds (reserved for Adolescent).
- That `f1`-`f8` were not read before the run rests on this session's word.
- `f1`-`f8`, `s2` and seeds 80001-80012 are now used.
