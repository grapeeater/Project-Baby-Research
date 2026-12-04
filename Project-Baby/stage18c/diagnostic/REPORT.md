**Public copy:** some diagnostic artifacts remain local. This historical report includes an initial hypothesis resolved by the later B′ provenance note.

# Post-Fable diagnostic campaign: report

Baby remains **Child**. Stage XVIII-c is unfinished and unregistered. No learner file, requirement, protocol, checkpoint or earlier evidence was changed. Nothing was registered, examined, promoted, pushed or merged. All work used previously used development worlds and seeds on this machine. Learner corrections were not implemented and await owner authorization.

Labels used below: **Confirmed** means directly measured, in every case where it is claimed. **Contributing** means measured and associated with the outcome, but not sufficient on its own. **Hypothesis** means consistent with the data but not isolated. **Unresolved** means open.

Fable's three review documents were not found anywhere on this machine. The lab, Desktop, Documents and the Codex/opencode worktrees were searched. This report tests the final mechanism as stated in the owner's brief, together with the campaign records (`campaign/DIAGNOSIS.md`, `campaign/REPORT.md`).

## 1. Recovered evidence

All 155 files changed by Devin's commit `b81cd137` (branch `origin/devin/1796170973-stage18c-memory-routing`, parent `e595cf7`) are archived under `../recovered/b81cd13/` (local-only artifact). Of these, 150 were missing from the working branch, 4 differed and 1 was identical. Each file was written byte-exact from its git blob and verified with `git hash-object` (155/155). The manifest (local-only artifact) lists the original path, status, blob hash and size of each file. The recovered `.py` files, including Devin's `learner_route.py`, are archive copies only. They are not on any import path and were not merged.

Among the recovered records is `route-worklog.md`, the full development log of the routing work. It matters for this campaign because it records which variants were already tried and rejected. Examples include dropping retained ambiguous tasks (`openturnsafe`), copying followed tasks back into the original memory (`openturncopy`), streak and window gates, and store-only routing. It also shows that retention was introduced specifically to raise Stage XVI old-rule recall (A4): on seed 72001 recall went from .771 to .792, and alpha went from .50 to .667.

## 2. Does Fable's mechanism hold? (Phase 2)

### Tools and validity

The diagnostic tracer (`trace_near_v3.py`) wraps the unchanged learner in a subclass that only records state and then calls the original code. The proof that it does not alter behaviour is exact reproduction. **All 15 full traces and all 162 panel lifetimes reproduce the saved development results field-for-field**, and every probe-time ablation's "as is" run matches the saved acting scores.

The traced cases were the four assigned cases, plus Fable's own case as a calibration check. Each was run with V4 Pro (`fix`), EvidenceRouting and branching. The falsification panel covers all 54 look-alike cases (9 world sets × 2 seeds × 3 agreement levels), again with all three learners.

In each lifetime Baby lives in world A, then B, then C, then A again, then D. D is a look-alike of A: it has A's prerequisites and locks and agrees with A's choices in 45%, 60% or 75% of situations. Baby is then probed in D and in A. Serial 0 is the memory Baby built for A.

### The mechanism, step by step

| Step | Plain English | Result |
|---|---|---|
| M1 Entry | While in D, Baby wrongly decides she is still in A (a "false alarm"). Her A memory takes up a working copy that already learned the D tasks. Those D tasks are then judged against that same copy, so they look agreeable and stay on her A memory's list of unverified tasks. | **Confirmed as the main path, but not the only one.** In the traced losses, most of the D tasks still held in memory 0 at probe time entered through false-alarm settlement: 5/5, 11/15, 4/7, 11/13 and 7/13. The rest entered by ordinary learning at the start of D, before Baby noticed the change (`_add` at t480/481). |
| M2 Survival | When she leaves the A memory, retention keeps those unverified D tasks as "earlier" and rebuilds the working copy with them. | **Confirmed for 8 of the 10 panel losses**, where removing only the retained entries at probe time restores A. **Contradicted for the other 2**, which are the same case (q11/990102/0.75) under both V4 Pro and EvidenceRouting. There, Baby ended the lifetime still settled in the A memory after a false alarm at t598. No departure happened and no retained entry is involved. |
| M3 Displacement | When probed in A, Baby takes the D answer where her established A knowledge holds a different, correct answer. | **Confirmed in all 10 losses.** 6–20 such actions per traced case, and every one failed. The working copy contains *both* answers for the situation, so the old checker (one unambiguous unverified answer) could not see them. That is why the first trace showed an "empty" unverified set. |
| M4 Penalty | Each failed D answer lowers the A memory's evidence score, even though its established knowledge was right. | **Confirmed.** On failures of view-only answers, the A memory's score fell by 15.4 to 29.9 in total per EvidenceRouting case. Failures of established answers barely moved it (+0.8 to +2.8). |
| M5 Amplification | After the drop she switches to a memory with no evidence and keeps failing there. | **Confirmed as the deciding factor between a minor slip and a lost probe.** When a disputed answer fails on the first action of a probe, the A memory's score goes from 0 to about −1.3 while an untested memory sits at 0.0–0.2. The quick switch rule then moves her, and the probe fails: 9/9, 7/7, 8/8 and 2/2 times in the four EvidenceRouting cases. When the same failure comes after a few correct actions, her score is still positive, she stays, and the probe passes. Failures after the first switch made up 72/95, 59/76, 21/34 and 78/100 of failed actions. In the q11 case most failures happened before any switch (20/29). |

### Panel tallies (162 lifetimes, all reproduced)

| | V4 Pro | EvidenceRouting | Branching |
|---|---:|---:|---:|
| Original-world acting / established-only (mean) | .982 / .979 | .954 / .991 | .990 / .983 |
| Lifetimes acting below established-only in A (losses) | 3 | 7 | 0 |
| Losses with contested answers in memory 0 at probe time | 3/3 | 7/7 | – |
| Losses restored by resetting memory 0 to its established part | 3/3 | 7/7 | – |
| Losses restored by removing D-origin tasks from memory 0 | 3/3 | 7/7 | – |
| Losses restored by removing only retained ("earlier") tasks | 2/3 | 6/7 | – |
| Contested memory 0 **without** a loss | 9 | 2 | 0 |
| Lifetimes with a false alarm into memory 0 | 33 | 30 | 30 |
| Lifetimes with a retaining departure from memory 0 | 54 | 38 | 0 |

In plain English:
- **Every loss of original-world acting in all 162 lifetimes has the same footprint:** D answers contesting established A answers inside the A memory's working copy, with the established part alone answering correctly. No loss came through any other route.
- **The footprint is necessary but not sufficient.** V4 Pro carried it in 12 lifetimes and lost acting in only 3. Whether it does damage depends on M5: it does when a disputed answer is met on the opening action of a probe.
- **Branching** has the same false alarms (30 lifetimes) but no retention. It never carries the footprint and never loses.

### First meaningful divergence in each assigned case

- **EvidenceRouting q9/990102/45% (acting .45, established-only 1.0).** The contamination starts at **t485**, identically in all three learners: a false alarm into memory 0 files D tasks 480–485 as "surprising", which is not disqualifying, and installs 16 disputed answers. At t490, V4 Pro and EvidenceRouting leave memory 0 and retain 13 entries (5 from D); branching keeps none. V4 Pro and EvidenceRouting first act differently at **t496**: V4 Pro follows back into memory 0 (home silent, kin clean), while EvidenceRouting's distinguishing-choice rule declines. V4 Pro's later stay in memory 0 meets a mismatch at t517, which clears the list, and its last departure keeps nothing. EvidenceRouting never returns, so the contamination survives until the probes.
- **EvidenceRouting q9/990101/75% (.60 vs 1.0).** False alarms at t482, 500 and 507 are common to all learners. At t514 both routing learners leave memory 0, keeping 15 entries and 13 disputed answers. **At t515** V4 Pro follows back and EvidenceRouting does not. V4 Pro's next false alarm (t521) contains a mismatch, which resets the list, and its later departures keep 0–2.
- **EvidenceRouting q8/990101/45% (.80 vs 1.0).** The first D entry is ordinary learning at t480, followed by false alarms at t486 and t495. **At t510** V4 Pro follows back into memory 0 and EvidenceRouting declines. V4 Pro still ends with 5 D tasks and 8 disputed answers in memory 0, yet scores 1.0, because its failures came after positive evidence and caused no switch (4/4 probes stayed and passed).
- **V4 Pro q11/990102/75% (.75 vs 1.0; EvidenceRouting is identical).** This case is **a different mechanism from Fable's.** Baby remains settled in memory 0 for the end of D. A search at t592 ends in a false alarm at **t598**, one task before the probes. Memory 0 is the active memory and holds 13 D tasks as ordinary unverified experience (7 via false-alarm settlement, 5 by ordinary learning, 1 not attributed) with 12 disputed answers. Nothing is retained, and removing retained entries does not help (.75). Resetting memory 0 to its established part, or removing its D-origin tasks, restores 1.0. Branching took a different path from t156 and ended in a D memory.
- **Fable's calibration case, q9/990101/45%**, reproduces Fable's account: 13 retained D tasks, 22 disputed answers, 20 failed displacements, 26 switches, 100 failed actions. Here too V4 Pro and EvidenceRouting first act differently at a follow-back (t501) that EvidenceRouting declines.

### What this means

- **Confirmed:** the causal chain is entry (mostly the self-certifying false alarm), then survival (retention in 8/10 losses, or ending while still settled in 2/10), then displacement, then penalty, then a quick switch to an untested memory. The same self-certification flaw was already identified in the cycle12 contamination (`campaign/DIAGNOSIS.md`).
- **Newly established:** EvidenceRouting does **not create** the contamination. V4 Pro acquires the same contamination in the same lifetimes. V4 Pro escapes mostly **by accident**: its looser "follow" rule sends it back into memory 0, where a later mismatching task wipes the unverified list. EvidenceRouting's distinguishing-choice rule removes those return trips and so removes the accidental clean-up. V4 Pro's own losses (q11/990102/.75, q7/990102/.60 at .70, q12/990101/.60 at .95) show its protection is incomplete.
- **Contradicting evidence:** (a) q11/990102/.75 fails without retention. (b) Some entry is ordinary learning, not settlement. (c) The contamination is harmless in 11 lifetimes, so its presence alone does not predict failure.
- **Unresolved:** why the opening action of some probes meets a disputed answer and others do not. The data are consistent with the order of targets and with disputed answers on step-0 choices, but this was not isolated. Another open question is whether the q11 terminal-settlement pattern occurs at other points in a lifetime, rather than only just before an examination.

## 3. Natural Stage XVI variability (Phase 3)

The unchanged V4 Pro checkpoint was exported from `487df4f` (tree `2cad2424…`) and run on seeds 72004, 72005, 72007, 72008 and 72009: 80 lifetimes, one fresh process per lifetime, threads pinned, repeatable byte-for-byte. Seed 72006 was excluded, as previously recorded, because k1 lacks an unaffected probe.

**Provenance finding: the saved V4 Pro rows for 72001–72003 do not reproduce on this machine.** 41 of 48 rows match. Seven differ: three only in action counts, the others also in some success bits. Running the original batch shape, fresh processes, pinned threads, and HEAD instead of the export all give the *same* local rows, so worker reuse and code drift are ruled out. The cause is unresolved; a different numerical environment is a hypothesis. Locally, V4 Pro's pooled recovery on 72001–72003 is **16 tasks, which fails A2 (≤ 15)**, where the saved record says 14. This report does not treat that as noise. Both sets are kept, and the local set (`xvi/repro/r1-batch` (local-only artifact)) is used below because it shares an environment with the campaign's candidate runs.

| Seed | A1 first 30 (≥.75) | A2 tasks to 90% (≤15) | A3 late (≥.95) | A4 on return (≥.85) | A5 unaffected (≥.95) | A6 false | Per-seed rows failing |
|---|---:|---:|---:|---:|---:|---:|---|
| 72001 | .826 | 14 | .986 | .896 | 1.000 | 0 | – |
| 72002 | .860 | 17 | .951 | .854 | .969 | 0 | A2 |
| 72003 | .824 | 14 | .965 | .979 | 1.000 | 0 | – |
| 72004 | .844 | 15 | .944 | .917 | 1.000 | 0 | A3 |
| 72005 | .837 | 13 | .959 | .875 | 1.000 | 0 | – |
| 72007 | .875 | 12 | .986 | .854 | 1.000 | 0 | – |
| 72008 | .865 | 12 | .993 | .979 | .994 | 0 | – |
| 72009 | .882 | 12 | .979 | .917 | 1.000 | 0 | – |
| **Pooled 72001–3 (local)** | .837 | **16** | .967 | .910 | .990 | 0 | **A2 fails** |
| Pooled 72001–3 (saved record) | .842 | 14 | .974 | .910 | 1.000 | 0 | – |
| Pooled new five seeds | .861 | 13 | .972 | .908 | .999 | 0 | – |
| **Pooled all eight (local)** | .852 | 14 | .970 | .909 | .995 | 0 | – |

Between seeds, the spread is as follows:
- recovery: 12–17 tasks (SD 1.8)
- old-rule recall (A4): .854–.979 (SD .050)
- late success: .944–.993
- first 30: .824–.882

Per-family recall across seeds ranges from 2/6 to 6/6 for g7 and from 4/6 to 6/6 for beta, k3 and k5. Resampling whole seeds (2,000 draws) puts the eight-seed pooled recovery at 13–15 and pooled recall at .883–.938 (5th–95th percentile). All six pooled rows pass in 98% of resamples.

In plain English: a single seed can move recovery by ±2–3 tasks and recall by ±6 points with nothing changed. V4 Pro itself fails a per-seed recovery or late-success bar on 2 of 8 seeds, and fails the pooled recovery bar on the local three-seed panel.

**Consequences for previously reported differences (confirmed by row comparison):**
- EvidenceRouting on 72001–72003 recovers in 14/17/13 tasks; local V4 Pro takes 14/17/14. The campaign's statement that EvidenceRouting "worsened recovery in two of three rows" was a comparison against the non-reproducing saved baseline. Against local V4 Pro, EvidenceRouting is equal on recovery and better pooled (14 vs 16).
- EvidenceReturn and UnverifiedAdoptionSearch produce rows **48/48 identical** to local V4 Pro. Their recorded "16 tasks, A2 fails" result is V4 Pro's own local result, not an effect of the edit. The search-settlement repair (`search`) differs from local V4 Pro in 6 rows and has the same 16. **The rejection of the settlement repair on Stage XVI grounds is not supported by the evidence.**
- None of this excuses a failure. Any future candidate must pass all six pooled rows against a baseline re-run in the same environment, on the full eight-seed set.

## 4. Proposed corrections, reviewed against the evidence (research only, not implemented)

| | A. No retention / keep retained tasks out of the acting copy | B. On a false alarm, keep the pre-search working copy | C. Score established and unverified prediction failures separately |
|---|---|---|---|
| Step it targets | M2 survival | M1 entry (self-certification) | M4/M5 penalty and switch |
| Losses it addresses in the panel | 8/10 (the retained-entry losses). Not q11. | Probably most of the 8 retention cases and the q11 terminal settlement, because the D tasks would be judged against a copy that lacks D answers, which should mark many as mismatches and clear the list. **Not demonstrated.** It does not touch D tasks that enter by ordinary learning at the start of D. | Potentially all 10, because it stops the cascade. It does not stop the first displaced action. |
| What it could damage | Stage XVI A4 old-rule recall and changed-rule return: retention was introduced for them (72001 .771→.792; alpha .50→.667; beta 1.0 with follow). | Real rule changes inside one world. The side copy is how a law change learned during a search is kept on a "false alarm". Risks: A1/A2 recovery and changed-rule return. Also look-alike learning in D, because tasks lose their path into memory. | In-task switching everywhere it is used: Stage XVI A2/A4 recognition, alternation, and the twin/protection switching schedules. Unverified predictions are what signal a change of law. Largest risk surface. |
| Earlier evidence | `openturnsafe` (drop retained *ambiguous* entries) is not a test of A: the contaminating entries here are "surprising"/"clean". | The related `search` repair keeps the absorbed copy and only relabels tasks, so it is not B. Its Stage XVI rejection is invalid (see §3). It matched V4 Pro in the original world on Fable's case. | No prior test. `verifiedchoice`/`verifiedretry` changed *action* priority and failed. C changes evidence, not action, so it does not repeat them, but it shares their risk of slowing adaptation. |

**Recommendation: test B first, with an origin-scoped form of A as its paired control in the same screening round. Test C last.**

- **B** acts on the earliest step in the chain, which is the confirmed self-certification flaw. The same flaw caused the cycle12 contamination.
- **B** is the only proposal that plausibly covers both survival routes: retained entries, and the q11 terminal settlement.
- The scoped form of **A** tests survival directly and is the strongest-evidenced lever (branching, with no retention, has zero losses). Its known cost to A4 is why it should not be the default.
- **C** treats a symptom of the cascade, touches the most abilities, and on this evidence would leave displaced first actions in place.

Each proposal's cheapest disproof uses the 162-case panel and needs about 70 minutes on three workers. Predictions are fixed in advance:

- **B is disproved** if, on any of the 8 retention losses or the q11 case, memory 0 still holds disputed D answers at probe time and acting stays below established-only. It is also disproved if any of the 54 cases gains a false established fact.
- **Scoped A** (do not retain tasks admitted by a false-alarm settlement) **is disproved** if any of the 8 retention losses persists.
- **C is disproved** if the 10 losses persist with first-action switches. It also fails if the panel's D acting falls, even though C does not target D.
- Any survivor then faces the cheapest guard against known damage: Stage XVI alternate-condition rows on the hard seeds 72002, 72005 and 72007 (24 lifetimes, about 4 minutes), compared with local V4 Pro.

## 5. Exact plan for the next implementation campaign (awaiting authorization)

0. **Baseline environment.** All comparisons are against V4 Pro re-run locally: fresh process per lifetime, threads pinned, `py -3.12`, the export of `487df4f`. Saved baseline rows are reported but not used for pass/fail. Arms are dispatched by explicit name (the harness that silently substitutes is avoided).
1. **Implement B as a single isolated class** on top of `Fixed`, and separately on top of `EvidenceRouting`. On a false-alarm return, `_settle` keeps the pre-search working copy and classifies the returning tasks against it. Nothing else changes, and no constants change. Implement **scoped A** as a separate class: `_leave` with RETAIN excludes pending entries admitted by a false-alarm settlement. Unit-test each class against the traced lifetimes: q9/990102/.45 at t485 and t490, and q11/990102/.75 at t598.
2. **Screen** both, with the two baselines, on the full 162-case panel using `trace_near_v3 --summary`. Report the disproof criteria above, plus D acting/D established-only/false facts per agreement level, against the same lifetimes.
3. **Guard abilities** for any survivor:
   - Stage XVI alternate rows on 72002, 72005 and 72007.
   - Then all six rows on all eight seeds, against local V4 Pro.
   - Changed-rule return (`dev_route back 3`, 73001–73003).
   - The cycle12 case 99002 and the failed P6 lifetime (`dev_route failed`).
   - The twin/protection matched switching subset.
   - 360 planning and preservation probes.
   - Memory ≤ 16,000,000 bytes.
   Stop at the first required row that fails, and report it rather than tuning.
4. **Only if 1–3 pass:** the full XVIII-b comparison, replay and independent repeat. Then an owner decision on an independent audit. C is considered only if a survivor still shows first-action switch cascades.
5. **Reserved, not touched:** fresh seeds and worlds, registration, Stage XIX, promotion.

## Reproduction and files

Commands are in REPRODUCE.md (local-only artifact).

| Item | Path |
|---|---|
| Canonical traces | `traces/near-traces-v3.jsonl` (sha256 `b98de69f…`) |
| Panel | `traces/panel-v3.jsonl` (sha256 `a6dcd60b…`) |
| Analyses | `traces/near-traces-v3-analysis.json`, `traces/panel-v3-analysis.json` |
| Stage XVI new seeds | `xvi/fix-487df4f-72004-72005-72007-72008-72009.jsonl` |
| Stage XVI reproduction study | `xvi/repro/REPRO_FINDINGS.md` |
| Stage XVI variability | `xvi/variability-local72001-3.json`, `xvi/variability-saved72001-3.json` |

The superseded v1/v2 traces are kept, with the corrections disclosed in `traces/near-traces-V2-NOTE.md`. Resource use stayed within limits: at most three Baby workers at any time, about 200 MB per lifetime, and 6.9–8.3 GB of RAM free throughout. No unrelated process was touched.
