# Stage X (Toddler) — independent audit

Auditor: a separate session that did not build Stage X. Date: 2026-11-28. Branch `stage10`, HEAD `c378cfd`.
Nothing outside `stage10/audit/` was created, changed or committed. `verify.main()` and `study final` were not run.

**Bottom line: all seven registered gates (T1–T7) are CONFIRMED against the wording of `PROTOCOL.md`. No finding changes a gate outcome. Several findings limit what the pass means; the most important are that the `combo` probes are mostly not new combinations, and that decisions made while remembered contexts disagreed were not reported.**

## How to reproduce

From `Project-Baby`, in this order (about two minutes in total, local CPU):

```
py -3.12 -B stage10/audit/a1_gates.py          # raw records -> gates, task structure   (a1_gates.json)
py -3.12 -B stage10/audit/a2_drive.py          # frozen learner driven by auditor physics (a2_drive.json)
py -3.12 -B stage10/audit/a3_checks.py         # provenance, rerun, tamper, ablation, dev (a3_checks.json)
py -3.12 -B stage10/audit/a4_more.py           # T6 mutation test, memory figure          (a4_more.json)
py -3.12 -B stage10/audit/a5_report_claims.py  # report's change table and figures        (a5_report_claims.json)
py -3.12 -B stage10/audit/a6_extras.py         # small extra measurements                 (a6_extras.json)
```

`audit_common.py` holds my own physics (written from the protocol text), my own breadth-first shortest-solution search and my own bootstrap. `a1` and `a5` import nothing from Stage X. `a2` imports only the frozen `learner.py`. `a3`/`a4` import `World`, `run_lifetime`, `probe` and `check_row` to test them.

## Registration and freeze

- `PROTOCOL.md` is byte-identical at `a69e3e6`, at HEAD and in the working tree (blob `4d034f8`).
- No `.py` file, `PROTOCOL.md`, `DEVELOPMENT.md` or `accounting.py` differs between `515fcc2` and HEAD. `stage4/` and `stage9/` are unchanged since `636ab3b`.
- `a69e3e6` contains only `PROTOCOL.md` and `__init__.py`; the learner first appears in `515fcc2`.

## Verdict per gate

| Gate | Verdict | My numbers (from raw records, own code) |
|---|---|---|
| T1 Generalisation | **CONFIRMED** | Pooled 1920/1920 = 100%. Each of bench/combo, bench/layout, yard/combo, yard/layout: mean 1.000, bootstrap lower bound 1.000 (24 lifetimes, 10,000 draws, seed 80000). |
| T2 Composition | **CONFIRMED** | 856 of 960 successful `combo` probes = 89.2% (recomputed from the checkpoints' evidence lists, not from the stored flag; the stored flag agrees on all 960). |
| T3 Adaptation | **CONFIRMED** | Episodes 50–59: bench sudden 240/240, bench gradual 239/240 (99.6%), yard sudden 240/240, yard gradual 239/240 (99.6%). |
| T4 Retention | **CONFIRMED** | `unaffected` after change: 480/480 in each of the four family × condition cells. `return` 40–59: bench 475/480 (99.0%), yard 475/480 (99.0%). |
| T5 Validity | **CONFIRMED** | `blank`: 0/480 on every combo, layout and unaffected-after cell; `return` 40–59 bench 12.7%, yard 5.8% (highest single lifetime 45%). All under 50%. |
| T6 Honest uncertainty | **CONFIRMED** (second clause met only in a narrow sense, see F2) | 0 violations by the implementer's checker; 0 by three independent checks of my own over 472,324 rule-states and 2,654,248 evidence entries. Decisions under disagreement are reported (7,972 / 70,706 / 0 stopped — figures reproduce). |
| T7 Integrity | **CONFIRMED** | My replay of all 564,870 logged actions in 51,840 tasks agrees with every logged outcome, every `shortest`, `solved` and `success`. Stage IV: 31 tests OK. Stage IX: 11 tests OK. Peak learned memory 104,880 bytes as measured by them; about 195,000 bytes on a stricter count (F6). Limit 16,000,000. |

### Where the code differs from the protocol's words, and whether it matters

- **T1.** "Pooled" is coded as the mean of four category means. The cells are equal-sized, so it equals the pooled rate. No effect.
- **T2.** A "relation" is coded as the right choice for one dial step of one marking pair (or marking value). A relation's "episode learned" is the episode of its first recorded evidence, which may be a failed attempt. Prerequisite relations are not counted at all. Because every `combo` needs at least two targets × two steps, at least four such relations are always in play, which makes "two from different episodes" easy to meet. I recomputed under stricter readings: first *positive* evidence only (856); the two relations must be on *different targets* (856); the two must be at the *same dial step* (856); only combos whose needed chain never appeared in training (272 of 274 = 99.3%). The 104 that fail are scenes where everything was learned in a single episode. Outcome unchanged under every reading.
- **T3.** Coded as written. 165 of the 480 gated episodes per condition do not need a changed relation at all. Restricted to those that do: sudden 315/315, gradual 313/315. Outcome unchanged.
- **T4.** Coded as written. Restricted to `return` episodes that need the changed relation: 613/622. Outcome unchanged.
- **T5.** Coded as written (`blank` mean ≥ 0.5 on any T1/T4 cell would invalidate).
- **T6.** The checker compares each stored rule with the learner's own evidence list. See F3 for what that can and cannot detect. The "disagreement" count uses the definition fixed in `DEVELOPMENT.md` before the final run (several choices in dispute inside the current context). See F2.
- **T7.** `summary.json` has no T7 entry; the replay result is in `verify.json` and memory under `gates.memory`. `verify.py` passes if no assertion fires.

## Leakage and fairness checks (all clean)

- `learner.py` imports only `copy`. It receives the scene (family, target markings, goal indices, item colours), dial values, the held colour and action outcomes. It never receives a law, seed or `World`.
- Driving the frozen learner with **my** physics, with **no probes between episodes**, reproduces all 34,560 saved learning-episode logs and all 17,280 probe logs exactly, for all three arms. So probes do not feed back into a lifetime, and the environment behaves as the protocol says.
- Probes do not share state: rerunning each probe set in reverse order on fresh copies gives identical logs (0 differences). Checkpoints are unfrozen, at episode 59, and hold exactly the knowledge my independently driven learner ends with (192/192).
- No learned knowledge in any stable checkpoint mentions a marking pair that was absent from training. No held-out pair appears in any training, combo or unaffected scene. In `layout` probes every needed target is a held-out pair, and none of the 4,816 advances used a pair-specific rule.
- The three arms received identical targets, goals, items and laws on all 17,280 compared tasks. No episode exceeded its budget; the largest lifetime used 2,789 of 12,000 actions.
- Every saved task equals what `World` regenerates from the seed, on all law fields (51,840 rows). The law schedule matches the protocol table in all 192 worlds × conditions. Every change swaps the right choice for two marking values at one dial step.
- Development seeds (10001–10012) and final seeds (20001–20024) are disjoint. All 96 final laws (A and B, both families) are distinct and none equals any development law.
- `unaffected` probes: before and after sets are the same 20 tasks in all 96 lifetimes; no target carries a changed marking value; the right choice is identical under both laws for every target.
- Prerequisites are not vacuous. In every `combo` and `layout` probe the goal is blocked at the start. With prerequisite knowledge wiped from the stable checkpoints, success falls from 1920/1920 to 0/1920; with choice knowledge wiped, to 14/1920.

## Environment physics and the independent replay

- `verify.py` has its own transition function and its own breadth-first search, and does not use `env.Episode`. It does take the law from each saved record and regenerates scenes with `env.World`.
- Tamper tests on 360 real rows: a flipped `success`, a flipped `solved`, an inflated `shortest` and a flipped last outcome were each caught 360/360. No untampered row was rejected.
- A third implementation (mine, from the protocol text) agrees with both on every action.
- Limits are in F7.
- One wording point: the protocol says a used item "is consumed from the hand". In `env.py`, `verify.py` and my physics it is consumed only when the use succeeds. This does not change any shortest solution.

## Findings, ranked by severity

None overturns a gate.

**F1 (moderate) — `combo` probes are mostly not "new combinations".**
The protocol calls them "new combinations of learned markings". `World.scene("combo", i)` draws from the same generator and the same pool as training scenes of depth 2–3, with a different random stream. Of 960 baby `combo` probes, 364 (38%) repeat a training scene of that lifetime exactly (same target set and goal) and 686 (71%) have a needed chain that was already solved in training. Only 274 (29%) are new chains. Baby solved 274/274 of those, so T1 holds; T2 on those is 272/274. The report's "Held out: marking pairs, layouts and hidden laws" overstates: no layouts are held out separately from marking pairs.
*Reproduce:* `a1_gates.py`, keys `combo_exact_scene_seen_in_training`, `combo_needed_chain_seen_in_training`, `combo_novel_chain_*`; `a2_drive.py`, `T2.novel_chain*`.

**F2 (moderate) — Decisions made while remembered contexts disagreed were not reported.**
The handoff asked what Baby does "where retained explanations disagree on a tested outcome". The reported figure (7,972) counts ambiguity inside the current context, mostly early learning. I counted learning decisions where two retained contexts were each certain and named different choices: sudden 1,109 of 13,073; gradual 1,454 of 13,394; return 1,555 of 13,181; stable 0. Total 4,118. She acted on the current context every time and never stopped or sought evidence. In frozen probes the count is 0 of 45,564, but by construction: stable lifetimes end with one context (48/48), and `unaffected` tasks are those on which the contexts agree. So the gated probes cannot exercise context uncertainty. The report's "Uncertainty was barely exercised" and "Contexts are picked, not weighed" point at this without giving the number.
*Reproduce:* `a2_drive.py`, key `disagreement`.

**F3 (moderate to low) — The T6 check is an internal-consistency check.**
A rule and its evidence list are written together, and an observation that contradicts a rule causes the rule and its list to be deleted together before anything is stored. Contradicting evidence is therefore never kept beside the rule it contradicts, and zero violations is the expected result of the design. The check is still real: it reads the stored rules, it flagged 288/288 tampered rules in real checkpoints, and a mutated learner that overwrites a contradicted rule but keeps the old evidence scored 90–390 violations per `sudden` lifetime (0 in `stable`). To cover what it cannot see, I checked independently, after every learning episode of every baby and conventional lifetime: (a) every evidence entry matches an outcome actually logged in the episode it cites — 0 missing; (b) every entry is true of the hidden law in force in that episode — 0 false; (c) every prerequisite rule still allows the true prerequisite — 0 failures; (d) the context in force never denies an advance seen in that episode and never still allows a choice that failed while unblocked — 0 of 52,514 (baby) and 0 of 52,899 (conventional).
*Reproduce:* `a2_drive.py` totals; `a3_checks.py` section E; `a4_more.py`.

**F4 (low to moderate) — The probe sets are smaller and narrower than "20 tasks" suggests.**
- `layout`: each world has only 5–6 distinct scenes among its 20 probes (282 distinct in 960). Only three of the four held-out pairs can ever be a needed target; the fourth is never tested.
- `unaffected`: 5–9 distinct scenes per world; 460 of 1,920 repeat a training scene exactly; all are built from trained pairs. They are not "held-out" tasks in the handoff's sense.
- In every scene of the study at most one target carries any prerequisite marking value, so "all targets with some marking value" is always one target. The prerequisite chain has the same shape in every task and never changes; only choices change.
- A final seed defines one world per family, shared by all four conditions. There are 24 worlds per family, not 96.
*Reproduce:* `a1_gates.py` (`structure`, `structure_detail`); `a6_extras.py`.

**F5 (low) — The gradual adaptation window starts ten episodes after the mixing has ended.**
Episodes 40–59 are pure law B, so T3's window 50–59 measures the same thing in `gradual` as in `sudden`. During the mixing itself (episodes 20–39, not gated) baby succeeded on 92.3% (bench) and 87.7% (yard); conventional 85.6% and 74.8%. The report's "failures after" column shows this partly.
*Reproduce:* `a6_extras.py`.

**F6 (low) — The memory figure is understated, though far under the ceiling.**
The preserved Stage IX state is counted by its file size (21,633 bytes); loaded, it occupies 111,817 bytes by the same meter. Stricter total: 83,247 + 111,817 ≈ 195,000 bytes, about 1.2% of the ceiling. Peak is sampled after each learning episode, not during the temporary copies made inside an episode. The stored `peak_bytes` is not exactly reproducible: 5–7 of 576 lifetimes differ by up to 160 bytes between runs (process state), the maximum being unaffected.
*Reproduce:* `a6_extras.py` (`stage9_checkpoint`); `a3_checks.py` (`peak_bytes_differs`); `a4_more.py`.

**F7 (low) — What `verify.py` alone would miss.**
The row replay cannot notice failed actions deleted from a log: 49 of 58 rows doctored that way (failures removed, success claimed) passed `check_row`. Only the rerun from seed would catch it, and the rerun uses the code under test. `check_file` compares only the law's choice table with the regenerated world, not its axis or prerequisite fields. Neither gap is live here: my rerun of all 576 lifetimes gives identical rows and byte-identical checkpoints, my independent drive reproduces every log, and all law fields match.
*Reproduce:* `a3_checks.py` sections A+C and D.

**F8 (low) — The Stage IV and Stage IX tests say nothing about Stage X.**
They pass (31 and 11), as registered. They exercise unchanged earlier code and no Stage X code. The report says the Infant memory is "preserved but unused" and that earlier learners were not run as baselines.

**F9 (low) — Reporting asked for by the handoff that is missing or thin.**
- Knowledge updates are not logged per action; only counts and the final evidence lists in checkpoints.
- The before/after comparison on the same `unaffected` tasks is in `summary.json` (100% both) but not in the report.
- `conventional` and `blank` gate-level results are not tabulated in the report. The change table shows `conventional` only for `return`; in `gradual` it is notably worse than baby (yard: 2.75 early failures and 59 actions, against 1.04 and 28).
- Repeated rule components are not reported. Whole laws are distinct, but the prerequisite family is small: 27 distinct structures among 48 final worlds, 19 final worlds share theirs with a development world, and 42 share a choice table with one. The learner carries nothing between worlds, so this is not a leak.
- No verification time cap was registered or recorded (file times suggest about 32 seconds).
- Overall failures are not stated: baby failed the tight budget in 1,003 of 11,520 learning episodes, and succeeded on 61% of the first ten episodes.
- The T2 "evidence from the original acquisition" is stored only as a yes/no flag per probe; the evidence itself has to be dug out of the checkpoints.

**F10 (informational).** In `test_stage10.py` the `layout` assertion checks membership in the union of held-out and trained pairs, which is every pair, so it cannot fail. Blank's 0% on probes is close to guaranteed by construction (erased, frozen, budget of shortest + 2); its `return` successes are all on single-target tasks (89 of 306; 0 of 654 on dependent tasks).

## The report's factual claims

Every number I could test reproduces: the gate table, the replay counts (564,870 / 51,840 / 1,920 / 576), the whole "After a change" table (all rows equal `summary.json` and my recomputation), the "eighth to a fifth of the failures" (0.125 and 0.20) and "a ninth of the actions" (0.115 and 0.117), 99.0% against 94.8% and 92.9%, 7,972 / 70,706 / never stopped, no disputed choice in probes (0 of 41,008), 2,789 actions, 31 and 11 tests, 104,880 bytes, commit `515fcc2`, law distinctness. `conventional` does clear T1–T4 (100% on every cell except `return`, 94.8% and 92.9%). Development seeds 10001–10012 pass every gate under the frozen code, as `DEVELOPMENT.md` says. CPU time (133 s), run time (25 s) and slowest decision (39 ms) match the saved records but cannot be re-measured.

The limitations section is candid and accurate as far as it goes. Material points it omits or understates: F1, F2, F4, and the nature of the T6 check (F3). One phrase is wrong: "Held out: marking pairs, layouts" (F1).

## Was the final evaluation run more than once, or tuned on?

- The run is deterministic, so the result files cannot show how many times the same code ran. The risk that matters is the final seeds being run on earlier code and the code then changed.
- Evidence against that: three linear commits with no amends or resets in the reflog; result files written 12:18:21, 26 seconds after the freeze commit (12:17:55), matching the recorded 24.6 s run; no source file modified after the freeze; `final()` refuses to run if `results/` exists and refuses uncommitted code.
- I also read the building session's local command log (outside the repository, read-only). It shows the gates written and committed before `env.py` and `learner.py` were written; development commands using only seeds 10001–10012; both fixes made on those seeds; and `study final` issued once, chained directly after the freeze commit. Final seeds appear earlier only as the constant in `study.py`.
- What this cannot establish: that nothing was run in another terminal or session. That cannot be proven from files. The pre-fix code is not in git; the failing development figures (yard `combo` 0.27) exist only in that session log.
- All 12 development seeds were used both to find and to confirm the planner fix, so there was no untouched development set.

## What I did not check

- The owner's approval of the two tightenings (taken as stated in the assignment).
- The Stage IV and Stage IX formal studies; only their unit tests were run.
- Timing figures, beyond reading them from the records.
- Behaviour on any world, seed or budget outside the registered ones (deliberately: no new experiment).
- Dependence on Python or numpy versions; all runs used the local `py -3.12`.
- `verify.main()` end to end; I tested its functions and reproduced its counts by other means.

## One-line bottom line

All seven registered gates (T1–T7) are confirmed as written; no promotion-blocking defect or leak was found, and the pass should be read alongside F1–F4.
