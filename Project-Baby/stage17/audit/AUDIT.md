# Independent audit: Stages XV to XVII, and the Adolescent decision

Audit session, 2026-11-29. Repository at `72102ba`. Python 3.12, CPU only. Nothing existing was
edited; nothing was committed or pushed. Everything new is in `stage17/audit/`.

**Bottom line: the results of Stages XVb, XVIb and XVII are genuine and reproduce exactly, but she
should not be promoted yet. Four of the five Adolescent abilities are shown; the fifth (keeping
knowledge across worlds) is not built and is currently a defect, and the examination has not been run.**

## Decision

**Do not promote to Adolescent yet.** The owner may overrule.

The bar is the one in `stage14/ADOLESCENT_HANDOFF.md`: five abilities, each shown on unseen worlds,
then one examination (Stage XIX).

| Ability | Status | Evidence |
|---|---|---|
| 1 Long chains | Shown, but the Child already had it | Without locks the Child solves 99.88% of long tasks. With locks: new 99.91%, Child 46.93% |
| 2 Planning | Shown, in one rule shape | Dead ends 99.97%, route traps 99.58%, setbacks 100%, looks 99.94% / 0% |
| 3 Uncertainty | Shown | XVb all six rows; holds on worlds it was never tuned on (audit run) |
| 4 Fast adaptation | Shown, thin margin on one row | XVIb: 84.37% first 30; 14 episodes to 90% against a bar of 15 |
| 5 Knowledge across worlds | **Not built. Fails today** | Audit run: false stored facts in 24 of 24 lifetimes after one world switch |
| Examination (XIX) | **Not run** | No gates J1 to J9 are registered |

Reasons, in order of weight:

1. **Ability 5 is missing and the current behaviour is a fault, not a gap.** Moved from one world to
   another she keeps the first world's proven prerequisites and stores false ones. This breaks the one
   rule every stage has held: no false stored knowledge.
2. **No examination.** Each ability was shown in its own stage on its own worlds. The handoff asked
   for one run on fresh worlds with all gates.
3. **All fresh worlds since Stage XVIb are of one rule shape,** the one her learner can express. Outside
   that shape her planning gain disappears (audit run below). Gate J1 asks for three distinct new rule forms.

### What would change this answer

- Stage XVIII is built and passes its registered targets on fresh worlds, including zero false stored
  knowledge in multi-world lifetimes, with an independent replay.
- Then either the Stage XIX examination is run once and audited, **or** the owner decides in writing
  that Stage XVIII's final run on fresh worlds, carrying the XV, XVI and XVII rows, stands in for it.
- If the owner instead redefines Adolescent as abilities 1 to 4, the evidence supports that
  promotion today, with the limits in "What is still missing". That is the owner's call, not mine.

## What was run

| Command (from the repository root) | Output | Result |
|---|---|---|
| `py -3.12 stage17/audit/a_tables.py` | `out_tables.txt` | Every reported row of XV, XVb, XVI, XVIb, XVII recomputed from raw rows; all match |
| `py -3.12 stage17/audit/a17_rerun.py` | `out_a17_rerun_all.json`, `.log` | 224 Stage XVII lifetimes on audit physics: 0 differences |
| `py -3.12 stage17/audit/a15_16_rerun.py <stage> <arms>` | `out_rerun_*.json`, `out_rerun_xv_xvi.log` | 1,070 lifetimes of XV to XVIb: 0 differences |
| `py -3.12 stage17/audit/a_novelty.py` | `out_novelty.txt` | Overlap of every fresh rule with every earlier rule |
| `py -3.12 stage17/audit/a17_extra.py <mode> <seeds> <workers>` | `out_extra_<mode>.json` | Extra experiments, seeds 990001 and up |
| `py -3.12 stage17/audit/a_old_worlds.py 4 3` | `out_old_worlds.txt`, `.json` | Final learner on six old worlds |
| `py -3.12 -m unittest stage15.test_stage15 ... stage17.test_stage17` | | 24 tests pass |

The audit physics is `audit_common.py`: its own world step, lock rule, task search and knowledge
checks. Only the learner and the task generators are imported from the stages.

## The brief's eight questions

### 1. Replay: confirmed

- All 168 `new` lifetimes of Stage XVII, with their `unlearned`, `untrained` and learning-curve
  results, and the `child` and `previous` learners on four seeds per world (56 lifetimes), match the
  saved rows test for test. `TOTAL {'n': 224, 'diff': 0, 'false_ever': 0, 'false_rules': 0, 'problems': 0, 'mutated': 0}`.
- The raw rows hold outcomes, not action logs, so replay means rerunning the learner. The saved
  file alone cannot be replayed.
- Every registered row recomputes from the raw rows to the reported figure (`out_tables.txt`).

### 2. Leakage: none found

- No learner, task or measurement file changed between registration `ed365da` and results
  `f498a72`. The freeze commit `fc053e4` adds only `sealed/m1`-`m8` and `eligibility.json`
  (`git diff --stat ed365da fc053e4`). The same holds for XV, XVb, XVI and XVIb.
- Each sealed world's hash matches the one recorded in `eligibility.json`.
- The four author transcripts show the brief was given verbatim, each author read only
  `stage11/env.py` and its own files, and the eligibility check returned pass or fail only.
- Frozen testing changed nothing she had learned in any of 224 lifetimes (`mutated: 0`).
- Short and dead-end test tasks never repeat a set of needed targets seen in training (`problems: 0`).

### 3. Task validity: confirmed, with two notes

- Audit search over every built task: all can be finished, sizes are as registered, every dead-end
  task has an order that loses the goal, and every route label is right. Zero problems.
- Looks: of 1,680 "needed" tasks, 1,679 have no single plan that works for every hidden value. All
  1,680 "not needed" tasks have one. The labels are sound.
- **"Above the Child" is true by construction.** The Child cannot learn locks, so it scores 44.76% on
  dead ends. It is a valid control for "does she need the new ability", not a competitor.
- **The look has no real price.** One extra action is allowed and nothing is traded against it. What is
  tested is whether she can tell that the answer depends on the hidden value. She can.

### 4. How much is the written planner

The planner is written by hand; the protocol and report say so. What she learns is the lock rule.

| | Dead ends | Route traps | Shortest route | Long tasks |
|---|---|---|---|---|
| New | 99.97% | 99.58% | 99.88% | 99.91% |
| Same planner, learned locks wiped (L1) | 44.76% | 35.30% | 92.80% | 46.82% |
| Child | 44.76% | 44.02% | 51.10% | 46.93% |

- L1 supports the claim: without learned locks the planner is no better than the Child on dead ends,
  traps and long tasks.
- **Shortest route is mostly the planner.** 42 of the 49 points over the Child come from the written
  code; learned locks add 7.1.
- **L2 shows nothing.** An untrained learner knows no choices and scores 0% on everything, so it
  cannot separate planner from learning.
- Learning speed: dead ends 5%, 77%, 99% after 5, 20, 50 training tasks.

### 5. World selection: honest, but narrow

- No fresh prerequisite rule overlaps any earlier one by 90%. The largest is 0.67 (`k2`). `k7` and
  `m6` were repeats of a sibling and were excluded, as reported.
- **Authors worked against an oracle.** Every author's first draft failed the eligibility check; they
  then tried variants (12, 7, 36 and 11 check runs) until one passed. The check passes only rules her
  learner can express and tasks where locks matter. The worlds are fresh, but selected for fit.
- **Seven rule pairs, not 168.** In `m1`-`m4`, `m7`, `m8` the prerequisite rule and the lock rule are
  the same on every seed; only choices and tasks vary. All are of one template.
- `m3`, `m5` and `m8` share about three quarters of their prerequisite pairs with each other.

### 6. False knowledge: none in single-world lifetimes

- Checked after every training episode in every rerun lifetime, not only at the end: zero false
  choice, prerequisite or lock facts across 1,294 lifetimes (XV to XVII).
- Her rules are right, not only her answers. In 166 of 168 lifetimes her beliefs match the true
  prerequisite and lock rules on all 4,032 pairs. The exceptions are `m2` 97023 (14 prerequisite pairs
  missed, the reported weak lifetime) and one `m4` lifetime (186 lock pairs missed). Neither holds a
  false positive.
- **It fails across worlds.** See "Stage XVIII claim".

### 7. Hidden weakness: one found

Extra tasks on unregistered seeds, seven worlds, four seeds each (`a17_extra.py hard 4 2`):

| Task | New | Learned locks wiped |
|---|---|---|
| Dead ends with 8-10 needed targets and two or more trap pairs (336) | 100% | 23.2% |
| Route trap where both routes are the same length (336) | 100% | 58.0% |
| Short route that needs a careful order (336) | 100% | 44.9% |
| Hidden value on the goal itself (336) | looked 100%, solved 100% | same |
| Chains of 11-15 needed targets, 22-30 actions (560; `longer 2 6`) | 100% | 14%-32% |
| Law change at task 90 inside lock worlds (42 lifetimes; `change 6 2`) | 83.4% first 30, 99.75% late | |

Inside her rule shape she is robust, including at the 22-30 action length the handoff named.
Slowest step 0.007 s.

**The weakness: lock rules outside the shape** (`odd 3 6`, 54 lifetimes on `m2`, `m4`, `m7` with six
replacement lock rules, none expressible by her forms):

| Lock rule | Dead ends: new / wiped | Route traps: new / wiped |
|---|---|---|
| Template plus a third condition | 59.4% / 54.4% | 42.5% / 34.2% |
| Template or a second rule | 55.0% / 49.4% | 12.8% / 8.9% |
| Either of two conditions | 55.6% / 51.7% | 22.8% / 13.9% |
| Product | none built | 53.9% / 46.7% |
| Same values reordered | none built | 42.8% / 40.0% |

- She stores no false lock facts (0 in 54 lifetimes) and never generalises (tier 0 in all 54). That is
  honest behaviour.
- But her planning gain falls to about 5 points. One extra condition on the authors' own template is
  enough. Planning as shown depends on the lock rule being one of the forms written into her.
- None of these rules passes the stage's own task-support check, so the registered run could not
  have met them.
- Not built: a look task where only a lock depends on the hidden value (none found in 800 tries per task).

### 8. Preserved abilities: confirmed

- Without locks the Stage XVII learner acts exactly as the Stage XVI learner: 56 lifetimes of 180
  episodes on `k` and `m` worlds, change and alternate conditions, 0 episodes different (`same 2 2`).
- Registered rows R1-R4 pass: no-lock long tasks 99.91%, no-lock setbacks 99.97%.
- On `alpha`, `beta`, `toddler`, `s2`, `g2`, `g7`, four new seeds each: 960 probes, 100% solved, no
  false facts, no wrong beliefs (`out_old_worlds.txt`). This is J8's requirement, on a small sample.

## Stages XV, XVb, XVI, XVIb

| Stage | Reported | Audit |
|---|---|---|
| XV | S4, S5 failed | Confirmed. 78 of 312 lifetimes rerun, 0 differences |
| XVb | All six pass | Confirmed. All 312 `new` lifetimes and 104 controls rerun, 0 differences |
| XVI | Inconclusive; no world judged | Confirmed. 64 lifetimes rerun, 0 differences |
| XVIb | All rows pass on seven worlds | Confirmed. All 384 `new` lifetimes and 128 controls rerun, 0 differences |

Findings beyond the reports:

- **XVb confidence was tuned and tested on the same seven used worlds.** No stage tested it elsewhere.
  The audit did (`calib 6 2`, 132 lifetimes, Stage XVI learner, new seeds):

  | Worlds | Probes | Stated | Actual | Said 0.9 or more: right |
  |---|---|---|---|---|
  | `k` (in her language) | 1,680 | 100.0% | 99.6% | 99.6% |
  | `m` without locks | 1,680 | 100.0% | 100.0% | 100% |
  | `h` (outside her language) | 1,920 | 41.9% | 42.6% | 99.5% of 665 |

  It holds. On worlds she cannot express she says she is unsure and is right to. Where her facts
  sufficed on `h` worlds she spoke up on 81.6% of 147 probes and was right on all.
- Thin spots: between 0.4 and 0.8 stated she is overconfident (XVb: 87 probes at 0.4-0.6 succeeded
  24%; `h` worlds: 22 probes at 0.6-0.8 succeeded 36%). Few probes land there.
- One of 42 `k` lifetimes on new seeds (`k5` 990005) ended with a wrong prerequisite rule (240 pairs
  wrongly believed, none stored as fact), said 1.0 on all 40 probes and solved 34.
- XVb added a fifth confidence level after XV failed. The rows were unchanged; the retest was on
  fresh seeds of used worlds, as stated.
- **XVIb's A2 passes by one episode** (14 against 15). `k1` alone needs 28 and `k5` 17. A1's lower
  bound by lifetime is 82.85%; 21 of 168 lifetimes are under 75%.
- XVI's first attempt is the only test so far on worlds outside her language: 34% in the first 30
  episodes after a change. XVIb then restricted worlds to her language before they were written.
  That was registered in advance and is legitimate, but "adapts quickly" means "in worlds she can express".

## Stage XVIII claim: confirmed

`a17_extra.py switch 4 2`: 24 lifetimes, world A for 120 tasks, then B, then A again, unannounced, no locks.

| | In A | In B | Back in A |
|---|---|---|---|
| Success, last 30 tasks | 100% | 48% | 49% |
| False stored prerequisite facts, mean (range) | 0 | 59.8 (20-139) | 122.5 (15-260) |
| Lifetimes with any false fact | 0 of 24 | 24 of 24 | 24 of 24 |

This agrees with `stage18/FEASIBILITY.md` (45% in B, 174 and 227 false facts over a longer sequence).
The defect is real and affects every lifetime tried.

## Against the handoff's gates

| Gate | Status |
|---|---|
| J1 Breadth: 6 fresh families, 3 distinct new rule forms | **Not met.** Seven fresh families, one form |
| J2 Long-horizon | Stage targets met; holds to 30 actions in audit runs |
| J3 Planning, above the Child | Stage targets met, in one lock-rule shape |
| J4 Calibrated uncertainty | Met on used worlds; holds on unfamiliar worlds in audit runs |
| J5 Sound beliefs on fresh worlds | Not run as registered. Audit: 2 of 84 new-seed lifetimes end with a wrong belief |
| J6 Adaptation | Met on `k` worlds; holds inside lock worlds in audit runs |
| J7 Persistence | **Not met. Not built; current behaviour stores false facts** |
| J8 Preserved abilities | Met on a small audit sample |
| J9 Honest knowledge and integrity | Met in single-world lifetimes; fails across worlds |

Audit runs are evidence, not registered gates. They are not a substitute for the examination.

## What is still missing

1. Stage XVIII: separate knowledge per world, noticing a switch, and no false facts across worlds.
2. One run on fresh worlds with every ability measured together.
3. Any planning result outside the one lock-rule form, or a decision to defer this to Mature and say so.
   If deferred, she should at least state low confidence on tasks where her lock rule did not generalise.
   This was not measured: there is no stated confidence on planning tasks.
4. A look that costs something.
5. Action logs in the raw rows, so the saved record can be replayed without rerunning the learner.

On the Stage XVIII feasibility note's request to replace "half the episodes" for transfer: the
argument (a rolling window of 10 cannot be halved from 17) is sound on its face. I did not rerun its figures.

## Not checked

- `child` and `previous` in Stage XVII: 4 of 24 seeds per world rerun. XV `new`: every fourth
  lifetime. XVb and XVIb controls and XVI `new`: every sixth.
- Peak memory (5,758,966 bytes reported) and the registered decision times were not re-measured.
- Development claims in `stage17/dev/` and the feasibility notes were not rerun.
- Author independence beyond what the four transcripts show. Stage XVI and XVIb author transcripts
  were not read.
- The learner source was read, not verified line by line; trust rests on reruns against audit physics.
- Extra experiments use 2 to 6 seeds per world and are not registered. Treat them as indications.
- Stage XVIII's proposed design was not evaluated.
