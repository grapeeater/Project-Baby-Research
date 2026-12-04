# Final architectural review and implementation campaign: report

**Public copy:** large raw records and some local diagnostic artifacts are retained locally and are not included in this publication. References to them below describe the original evidence.

2026-12-04. Development on used worlds and seeds only. Nothing was registered, examined or promoted. No requirement, threshold or graduation rule was changed. Baby's classification remains **Child**; Stage XVIII-c is unfinished and Stage XIX outstanding. Development comparisons in this report are not graduation evidence.

Files: `stage18c/final/` (`DIAGNOSIS.md`, `PLAN.md`, `learner.py`, `run.py`, `analyze.py`, `test_final.py`, `results/`).

## For the owner, in plain English

Baby keeps one working picture per world she knows. That picture mixes what she has firmly established with things she has only seen and not yet confirmed. When she suspects she is in a different world, she goes searching. While she searches, a copy of the world she left keeps learning on the side, in case she never really left.

The flaw was in what happened when the search ended with "I was home all along" (a false alarm). She took that side copy back as her working picture, and then checked the search's experiences against a copy that had already learned them. Every experience agreed with itself, so experiences from a look-alike world went in labelled as consistent. Later they were carried along with the memory and displaced what she really knew. This is how V4 Pro lost ground in its original world in three of the 54 look-alike lifetimes, and how its cycle12 schedule produced two false established facts.

The correction (called B′ below) is to file a false alarm the same way she files everything while settled. She goes back to her working picture from just before the search, then takes the search's experiences one at a time. Each is judged against what she held before it and is then learned. A real change in the rules is still learned. A contradicting experience is recorded as contradicting, so nothing gets carried forward under a false label. No new constant, threshold or switch was added, and one special case was removed.

**Result (development only):**
- Look-alike panel: all three of V4 Pro's original-world losses are gone, with no new loss.
- Stage XVI: passes all six rows on eight seeds. Recovery goes from 14 tasks to 13 and old-law return from 0.909 to 0.917.
- Changed-rule return: 0.85 to 0.93.
- Contamination: the cycle12 false facts are gone.
- Planning: 360/360 probes.
- Full Stage XVIII-b comparison: every row passes, and the figures are equal to V4 Pro's or slightly better. The record replays with no disagreement, and an independent repeat of all 324 lifetimes is identical.

Two other corrections were tested and rejected on the evidence:
- **Strict B** threw real rule changes away and failed Stage XVI recovery.
- **Narrow A** fixed the look-alike losses but created new false facts on the cycle12 and cycle6 contamination schedules.

**Outcome A (sustainable correction), on development evidence.** My recommendation is to retain the architecture, with V4 Pro plus B′ as the Stage XVIII-c candidate. Nothing was registered or promoted. Whether to examine Stage XVIII-c formally, and whether to keep the project, are your decisions.

What this campaign does not show: that the architecture will carry Baby to Mature. Weaknesses that remain:
- acting in a look-alike world;
- very rapid switching;
- one fit number per memory.

See sections 6 and 8.

## 1. Diagnosis

Full text, with line references, in `DIAGNOSIS.md` (written before any correction was run). In short:

- **Established knowledge** (`core`) is properly separated: `stage18b/learner.py:59`, grown only by `_establish` (`:148`).
- **Current belief, policy, evidence model, classification reference and what retention carries are all one object.** That object is the *view* `worlds[i]`: core plus every unverified task replayed in (`_add`, `stage18b/learner.py:216`). Classification counts the view's unverified answers as "held" (`:110`).
- **Temporary investigation** exists only during a search, as a scratch memory and a side copy of the memory left. She acts from the side copy while searching (`stage18/learner.py:259`, `:734`). At a false alarm, Stage XVIII-b made it the belief (`stage18b/learner.py:325–333`) and classified the search tasks against it. That classification is self-certification, and it is the **entry** step (M1) of every diagnosed loss.
- **Which rule produced an action** is not represented. **What a failure contradicts** is one fit number per memory, which drives switching, doubt and search.
- **Which memory receives experience** has at least seven routes, each with its own rule.

The loss chain has five steps: entry, survival (retention), displacement, penalty, amplification. Entry is an **implementation exception**, because every other settlement already offers search tasks one at a time, judged before they are learned. Displacement, penalty and amplification are by design.

**Confirmed after the diagnosis, by tracing (not inferred).** On the traced lifetime (q9/q10/q11/q12, seed 990102, share 0.45), V4 Pro's false alarm files all six look-alike search tasks as "surprising" against the self-certifying side copy. "Surprising" is not a contradiction, so retention may carry them. Under B′ the same tasks, judged one at a time from the pre-search view, contradict it. After the last of them, a "mismatch", only that contradicting entry is left, and retention never keeps a contradicting entry. This is why narrow A has nothing left to do once B′ is in place.

**Sources not available on this machine:** Fable's three later diagnostic reviews, and any Core-XS architecture review attributed to Diesel. The mechanism was taken from the recovered records, Fable's earlier audit notes (`stage18c/audit/AUDIT.md`, `AUDIT_2.md`) and the owner's brief. Core-XS served as inspiration only: no neural code, Dense v3 or training was used.

### Reproducibility discrepancy (Phase 2): resolved, confirmed

The saved V4 Pro Stage XVI rows (`dev/route-xvi-72001-3-fix.jsonl`) came from an earlier version of the learner, the routing candidate with adoption lineage switched off. That version reproduces them 48 of 48, exactly.

The runner resumes by arm name, so the rows were never recomputed after the learner changed. The post-Fable campaign's mixed `fix,branch` changed-rule batch is the same earlier learner: 24 of 24 match it, and only 7 of 24 match the committed V4 Pro.

The committed V4 Pro reproduces the local rows exactly. Its true recovery on seeds 72001–72003 is 16 tasks, and on all eight seeds it is 14, which passes. Details: `results/REPRO_NOTE.md`.

Consequence: earlier campaign rejections that cited "16 tasks, A2 fails" compared against a different learner. Every comparison here uses rows computed in this campaign, or saved rows shown to reproduce here.

## 2. Mechanisms: necessary, redundant, coupled

| Mechanism | Verdict | Evidence |
|---|---|---|
| Established part `core`, establishment bar | Necessary, properly separated | No false fact in any arm on the look-alike panel or Stage XVI |
| Side copy during search (Stage XVIII) | Necessary as an investigation workspace (she acts from it while searching) | Kept by B′ |
| Side copy becoming belief at a false alarm | **Coupled, and the cause of entry.** Removed by B′ | S1, G4 cycle12 |
| Retention (`Routed._leave` RETAIN, `Verified._leave`) | Coupled with entry under V4 Pro; safe once entry is fixed | Narrow A (cutting retention of false-alarm entries) is redundant once B′ is in place: 54/54, 128/128 and 24/24 lifetimes identical |
| Narrow A (no retention of false-alarm entries) | **Redundant** with B′, and harmful alone | Alone, it creates false facts on cycle12 (8) and cycle6 (4) |
| Routing flags (7 on in V4 Pro), EvidenceRouting | Compensating layers. Not removed: no evidence gathered here that they are unnecessary | Tuned on seeds 72001/72005 (`DIAGNOSIS.md`) |
| One fit number per memory; belief = policy | Coupled by design (displacement, penalty, amplification). **Not changed** | Correction C was not needed for the diagnosed losses |

## 3. Corrections implemented, and why

All are mixins in `stage18c/final/learner.py`. No existing learner or harness file was changed, except that `stage18c/study.py` imports the campaign classes into its learner list.

- **B, strict (`PreSearch`, arm `fixb`).** At a false alarm she returns to the pre-search view and pending list (`PreSearch._search_on` records them at the search's first task), then offers the search tasks the way other settlements do, leaving out contradicting ones. This removes the self-certifying exception.
- **Narrow A (`FalseAlarmUnretained`, arm `fixa`).** Entries admitted by a false-alarm settlement are marked (`Admitted`). At departure they are treated as contradicting, so no retention path carries them. Retention is otherwise unchanged.
- **B′ (`PreSearchStayed`, arm `fixb2`): the final candidate.** It was added after strict B failed Stage XVI. Its pass/fail conditions are in the `PLAN.md` addendum, written while its first panel was running and before any of its results were read. It returns to the pre-search view and pending list, then files every search task through the ordinary settled path (`Verified._add`). Each task is judged against the view as it stood before that task, then learned; a contradicting task resets the unverified list, as it does while settled. The result is exactly what would have happened had she never left. Learning is kept, and nothing is judged against a copy that already holds it. The code is `final/learner.py:60–67` and `:97–110`: about 20 lines, with no constant, threshold or flag.
- **Combinations.** `fixab2` (A with B′) was run as pre-registered and is identical to B′ on every lifetime, so it is not kept. Strict B with A (`fixab`) and the EvidenceRouting variants are in the file as tested and rejected arms.
- **C (failure attribution)** was not implemented. B′ removed every diagnosed loss without it, and the brief authorizes C only if A and B are insufficient.

## 4. Rejected approaches

| Approach | Rejected because | Evidence |
|---|---|---|
| B strict (`fixb`) | Fails Stage XVI A2: pooled recovery 16 tasks against the 15 limit. A real rule change met during a search was thrown away and had to be learned again | `results/g2-xvi.jsonl` |
| Narrow A (`fixa`) | **Critical:** new false established facts on cycle12 (8, V4 Pro 2) and cycle6 (4, V4 Pro 0) | `results/g4-safety.jsonl` |
| A with B′ (`fixab2`) | Identical to B′ on all 206 lifetimes compared, so it adds code for nothing | `results/*-ab2.jsonl` |
| B over EvidenceRouting (`erb`) | A loss remains (q9/990101/.45); D acting falls 5.6 points at share .6 | `results/s1-near.jsonl` |
| A over EvidenceRouting (`era`) | A loss remains (q9/990101/.75) | same |
| Further forms of B, C, threshold changes, removing retention wholesale | Not attempted: not needed, or excluded by the brief | — |

## 5. Matched baselines and candidate results

All runs: `stage18c/final/run.py`, fresh process per lifetime, BLAS threads pinned, three workers.

**S1. Look-alike panel**, 54 lifetimes per arm (9 sets × seeds 990101/990102 × shares .45/.6/.75). A loss is original-world acting below original-world established-only. There were no false established facts in any arm.

| Arm | Losses | Original acting | Look-alike acting | Look-alike established-only |
|---|---:|---:|---:|---:|
| V4 Pro `fix` (saved, reproduces) | 3 | .982 | .584 | .351 |
| Branching `branch` (saved) | 0 | .990 | .802 | .576 |
| EvidenceRouting (saved) | 7 | .954 | .819 | .567 |
| B strict | 0 | .994 | .575 | .337 |
| Narrow A | 0 | .994 | .582 | .362 |
| **B′** | **0** | **.994** | **.588** | **.359** |

B′ per share, look-alike acting / established-only: .778/.586, .556/.281, .431/.211 (V4 Pro .775/.547, .547/.278, .431/.228). Case by case, B′ equals V4 Pro in 41 of 54 lifetimes and is never worse in the original world.

**G1/G2. Stage XVI**, 128 lifetimes (seeds 72001–72005, 72007–72009). Required: A1 ≥ .75, A2 ≤ 15, A3 ≥ .95, A4 ≥ .85, A5 ≥ .95, A6 = 0.

| Arm | First 30 | Needed to 90% | Late | On return | Unaffected | False | |
|---|---:|---:|---:|---:|---:|---:|---|
| V4 Pro (this campaign = local baseline, 128/128) | .852 | 14 | .970 | .909 | .995 | 0 | passes |
| Narrow A | .852 | 14 | .970 | .909 | .995 | 0 | identical to V4 Pro, 128/128 |
| B strict | .824 | 16 | .972 | .911 | .995 | 0 | **fails A2** |
| **B′** | **.853** | **13** | **.970** | **.917** | **.995** | **0** | **passes**; 116/128 lifetimes identical to V4 Pro |

Hard seeds 72002/72005/72007 (48 lifetimes): V4 Pro recovery 13, return .861; B′ recovery 13, return .882. B′ per-seed return at 72005 is .833 (V4 Pro .875). Per-seed values are not judged.

**G3. Changed-rule return** (24 lifetimes, seeds 73001–73003). First five affected tasks back / all affected / all 30:

| V4 Pro (saved rows reproduced 24/24) | Narrow A | B strict | **B′** |
|---|---|---|---|
| .850 / .895 / .938 | .908 / .932 / .960 | .917 / .925 / .954 | **.933 / .939 / .960** |

**G4. Contamination cases**, most false established facts at once:

| Case | V4 Pro | Narrow A | **B′** |
|---|---:|---:|---:|
| Failed P6 lifetime (q7–q10, 99006) | 0 | 0 | **0** |
| cycle12 (q5/q7/q8/q9, 99002) | 2 | **8** | **0** |
| twin (q9–q12, 99003) | 0 | 0 | **0** (identical) |
| cycle6 (99002) | 0 | **4** | **0** |
| protect (99002) | 0 | 0 | **0** (identical) |

cycle12 success: V4 Pro .622, B′ .656. Share of tasks acted on under a false assumption: .535 against .372.

**G5. Planning and preservation probes:** 360/360 for V4 Pro, narrow A and B′. No training false facts.

**F. Full Stage XVIII-b comparison (B′)**, record `final/compare-fixb2/`. It covers 108 ordinary lifetimes and 216 switching schedules (324 lived by her), plus the reused `previous` and `truth` rows, all judged by Stage XVIII-b's unchanged `judge`. Matched baseline: `dev/compare-fix-1/`. That record was written after V4 Pro's last code change, and its 324/324 repeat run reads it, so it is the committed learner.

| Row | V4 Pro | B′ |
|---|---|---|
| P0–P10 | all pass | **all pass** |
| Back in A (strict) | .978 (.922) | .978 (.922) |
| First ten | .974 | .974 |
| Own memory after / later | 1.0 / .983 | 1.0 / .983 |
| Wrong world | .0068 | .0067 |
| Transfer ratio (strict) | .911 (.908) | .909 (.907) |
| Largest memory (P7, limit 16,000,000) | 13,968,170 | 13,968,170 |
| Ordinary lifetimes: false facts; share acted on false assumption | 0; .018 | 0; .015 |
| protect, twin | identical | identical |
| cycle12: lifetimes with a false fact (most) | 1 (2) | **0 (0)** |
| cycle6: success; facts established at end | .654; 0.6 | .671; 0.0 |

Of the 324 lifetimes she lived, 308 are identical to V4 Pro's. The 16 that differ are 10 cycle6, 4 cycle12 and 2 ordinary.

**Replay of the record (no learner):** 180,144 learning tasks and 358,560 questions replayed, 0 disagree; rows and figures recomputed from the record equal the saved summary (`results/f-replay-fixb2.log`).

**Independent repeat:** every lifetime was rerun into a separate folder, and **324 of 324 runs are identical**, largest memory 13,968,170 bytes (`results/f-verify-fixb2.log`). The comparison took 62 minutes and the repeat 60, on three workers.

**Unit tests:** `stage18c.test_stage18c`, `test_branch`, `test_campaign` and `final.test_final`: 22 tests, OK.

## Phase 5: how serious is each finding?

| Class | B′ (final candidate) | Rejected arms |
|---|---|---|
| **Critical failure** (new false knowledge, a required row failed) | None | Narrow A: false facts on cycle12 (8) and cycle6 (4). Strict B: fails Stage XVI A2 |
| **Meaningful regression** (by the pre-stated criteria) | None | `erb`: look-alike acting −5.6 points at share .6; a remaining loss in `erb` and in `era` |
| **Minor discrepancy** (recorded, not corrected) | Stage XVI return at 72005: .833 (V4 Pro .875), pooled passes. cycle6 facts established at end: 0.0 (V4 Pro 0.6). Look-alike established-only at share .75: .211 (V4 Pro .228). Failed-P6 lifetime memory: 10.85 MB (V4 Pro 10.76 MB) | — |

## 6. Weaknesses and reproducibility limits

- **Development evidence on used worlds.** The look-alike panel and the contamination schedules are the cases the failure was diagnosed on, and B′ was designed knowing them. The broad checks were not used to design it: Stage XVI on eight seeds, changed-rule return, planning, and the 324-lifetime Stage XVIII-b comparison. B′ is one rule with no constant to fit. Fresh worlds were not touched, as the brief requires. Only a formal run on fresh worlds would show whether this holds outside the development set.
- **B′ is the second form of B.** It was written after strict B failed A2. That failure is disclosed. B′'s conditions were written into `PLAN.md` while its first panel was running, before any of its results were read. It was the only further form tried.
- **The look-alike world itself is still handled poorly.** B′ protects the original world but does not improve acting in the look-alike world: .588, against Branching .80 and EvidenceRouting .82. This is a property of V4 Pro's routing layers, which B′ leaves untouched.
- **Rapid switching is still hard.** In the comparison's cycle6, success is .67 and about 69% of tasks are acted on under some false assumption, for V4 Pro and B′ alike. B′ establishes almost nothing by the end of cycle6 (0.0 facts on average against V4 Pro's 0.6). I count that as a minor discrepancy, not a regression.
- **Design-level couplings remain** (displacement, penalty, amplification): one fit number per memory, and the view used for action. No diagnosed loss needed them changed, so correction C was not attempted. Whether they cause losses on panels not run here is untested.
- **Per-seed variation.** B′'s Stage XVI return at seed 72005 is .833 (V4 Pro .875); the pooled row passes. Given the seed-level variability already recorded, this is probably noise, but that is a hypothesis.
- **Results resume by name.** `dev_route.run_partial`, `final/run.py`, and the `parts/` folder of `study.compare` (whose part names do not include the learner) never recompute a result already on disk. This is how the stale Stage XVI rows arose. In this campaign every arm name and output file was new. Rerunning a changed learner into an existing file or folder would silently mix versions.
- **Reproducibility.** All learner runs used pinned BLAS threads. The Stage XVI, changed-rule and look-alike baselines were reproduced here before they were used.
- **One operational slip.** Early in the campaign the mechanism test (one process) overlapped a three-worker reproduction probe for about two minutes, making four Baby processes. After that, everything ran in sequence.
- **Missing sources:** Fable's three later reviews and any Diesel Core-XS review (see section 1).

## 7. Simpler or more complex?

**In rules, simpler. In code, slightly larger, unless it is folded in.**

- **Rules.** Before, every settlement filed search tasks by "judge, then learn" except the false alarm, which certified itself. Now one rule covers all of them. B′ adds no constant, threshold or flag, and the compensating mechanism tested alongside it (narrow A) proved redundant and was not kept.
- **Code.** B′ is a mixin of about 20 lines over V4 Pro, so the chain is one class deeper. It also calls the old false-alarm path and then replaces its result. Folding B′ into `Verified._settle` would delete the self-certifying branch (`stage18b/learner.py:325–333`) and leave the learner smaller than V4 Pro. That change edits a committed stage's file, so it is left for the owner to authorize.
- **What did not change.** The 17-class chain and V4 Pro's seven routing flags remain. This campaign gathered no evidence that any of them can be removed, and removing them was not tested.

## 8. Can the architecture support Adolescent and Mature?

**Confirmed by this campaign (development evidence):**
- The diagnosed XVIII-c failures are removed without trading anything measured: original-world loss with look-alike worlds, and the cycle12 contamination.
- Stage XVI passes on eight seeds with better recovery.
- Every Stage XVIII-b row passes.
- The flaw was an implementation exception, not a fundamental limitation. The right fix removed a special case rather than adding a layer.

**Not established (hypotheses):**
- **Mature.** Later stages that demand fast adaptation among many similar worlds will press on the couplings that remain: one fit number per memory, belief used as policy, look-alike acting near .59, rapid-switching success near .67. Those would probably need correction C (crediting a failure to the rule that acted). It is not known whether the current structure can absorb that without a redesign.
- **Adolescent.** This campaign did not test Stage XIX, so it gives no evidence either way on whether the architecture fits it.

**Assessment.** The architecture can support finishing Stage XVIII-c; the decision to examine is the owner's. Whether it carries Baby through Adolescent into Mature is not shown. The strongest risk is the stack of routing layers tuned on its own evaluation seeds, not the memory model itself.

## 9. Retain, restructure or abandon

**Recommendation: retain, with V4 Pro plus B′ (`FixB2`) as the Stage XVIII-c development candidate.**

**Campaign outcome: A, a sustainable correction.** The candidate:
- removes the diagnosed losses;
- passes every required row set in advance (S1, G2, G4, G5, G6, F);
- adds no false knowledge, and removes some;
- adds nothing beyond the correction itself.

This is a development outcome on used worlds, not graduation evidence.

- **Not abandon.** The diagnosed failure was not fundamental. A single rule removed it, and every row measured improved or held.
- **Not restructure now.** No result in this campaign required it. The remaining couplings are recorded in section 6 as known limits, not fixed here.
- **For the owner to decide:** whether to fold B′ into `Verified._settle` (a small cleanup that removes the self-certifying branch); whether to examine XVIII-c formally; and whether the project continues at all.

## Reproduction

From `Project-Baby`, with Python 3.12. `final/run.py` pins BLAS threads itself. For `stage18c.study`, first set `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS` and `MKL_NUM_THREADS` to `1`. A `run.py` command into an existing file resumes it, so write to a new file to recompute.

```
py -3.12 -m unittest stage18c.final.test_final
py -3.12 -m stage18c.final.run near     stage18c/final/results/s1-near-b2.jsonl fixb2 3
py -3.12 -m stage18c.final.run xvi      stage18c/final/results/g2-xvi-b2.jsonl fixb2 72001,72002,72003,72004,72005,72007,72008,72009 3
py -3.12 -m stage18c.final.run back     stage18c/final/results/g3-back-b2.jsonl fixb2,fixab2 3
py -3.12 -m stage18c.final.run failed   stage18c/final/results/g4-failed.jsonl fix,fixa,fixb2 3
py -3.12 -m stage18c.final.run safety   stage18c/final/results/g4-safety.jsonl fix,fixa,fixb2 3
py -3.12 -m stage18c.final.run planning stage18c/final/results/g5-planning.jsonl fix,fixa,fixb2 3
py -3.12 -m stage18c.study compare stage18c/final/compare-fixb2 3 fixb2
py -3.12 -m stage18c.study replay  stage18c/final/compare-fixb2 3
py -3.12 -m stage18c.study verify  stage18c/final/compare-fixb2 3 <an empty folder outside the record>
```

Analysis (no learner runs) judges candidate rows together with the saved baselines:

```
py -3.12 -m stage18c.final.analyze near  stage18c/final/results/s1-near.jsonl stage18c/final/results/s1-near-b2.jsonl stage18c/final/results/s1-near-ab2.jsonl
py -3.12 -m stage18c.final.analyze xvi   stage18c/final/results/g2-xvi.jsonl stage18c/final/results/g2-xvi-b2.jsonl stage18c/final/results/g2-xvi-ab2.jsonl
py -3.12 -m stage18c.final.analyze back  stage18c/final/results/g3-back.jsonl stage18c/final/results/g3-back-b2.jsonl
py -3.12 -m stage18c.final.analyze other stage18c/final/results/g4-failed.jsonl stage18c/final/results/g4-safety.jsonl stage18c/final/results/g5-planning.jsonl
```

Earlier rows for `fix`, `fixb`, `fixa`, `erb` and `era` are in `results/s1-near.jsonl`, `g2-xvi.jsonl` and `g3-back.jsonl`; the reproduction probe is in `repro-xvi-72001-3-earlier-code.jsonl`.

## Housekeeping notes for the owner

- **Large untracked trace files from the post-Fable campaign**, about 540 MB: `stage18c/diagnostic/traces/panel-v3.jsonl` duplicates its three shard files. They were left untouched, because they are not this campaign's to delete.
- **Unrelated workloads.** Five Python processes unrelated to Baby (`corexs3.experiment` and two diagnostic scripts, started 2026-11-30) were running at full CPU throughout. They were not touched.
- **This campaign's new tracked data** is about 15 MB: `final/results/` and the comparison record `final/compare-fixb2/record.json.gz`. The independent repeat run was written to a temporary folder outside the project and deleted after it was checked.
