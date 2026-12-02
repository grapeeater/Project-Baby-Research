# Stage XVIII-c routing worklog (development, used worlds only)

Current branch implements controlled variants in `stage18c/learner_route.py`; baseline `learner_branch.py` unchanged.

Independent diagnosis reproduction: alpha seed 72001, first affected task after swap 160 (task 161): baseline branching solves from memory 0 while home remains 1; `_add` is never called and the task is written nowhere. Corrected follow gate uses settled choice failure in home view (not core), and does not require task success because Fable said "acted to its end".

First controlled Stage XVI run, seed 72001, 8 worlds, both conditions, 3 workers. Raw: `route-xvi-72001-1-branch-follow-reuse-consult-combined.jsonl` and gz. Summary:
- branch: first30 .833, to90 14, late .993, return .771, probes 1.0, false 0; A4 fail.
- follow: same except return .750; 36 follow events.
- reuse: identical to branch; reuse never triggered.
- consult: first30 .819, to90 16 (A2 fail), late .978, return .771.
- combined: same as consult, return .750.
Thus Fable corrections as implemented did not solve A4 on seed 72001; consult cost A2. Bottleneck found: follow can write a task to the right memory, but a 10-task stay often has fewer than 8 clean tasks after the first affected task; ordinary leaving discards the unverified rule before the next return.

Alternative implemented: `Retaining`/`FollowRetained`/`CombinedRetained`. Kin memories keep agreeing unverified tasks when left, marked `earlier` (UNFIT, never established); established knowledge unchanged. Alpha smoke: branch return .5/success168; retain .667/166; followret .667/167; combinedret .667/164. Beta smoke through partial xvi: retain return 1.0/success171 but 3 memories; followret 1.0/172 and 2 memories; combinedret 1.0/172 and 2 memories.

Full seed-72001 controlled result after retention run:
- branch return .771, success 164.6, first30 .771, late .947, memories 2.0, false 0.
- follow .750/166.1/.771/.964/2.0/0.
- reuse exactly branch; no reuse events.
- consult .771/163.2/.771/.932/2.0/0.
- combined .750/164.5/.771/.946/2.0/0.
- retain .792/164.5/.771/.946/2.38/0.
- followret .792/165.9/.771/.961/2.0/0.
- combinedret .792/164.9/.771/.950/2.0/0.
Per-family alternate return: alpha branch .50 -> retention variants .667; beta follow .833 but followret 1.0; g7/f6 remain .50. Thus retention is a real but insufficient improvement.

Detailed alpha trace (used development seed 72001): failures are no longer mainly missing knowledge. At task 122 Baby starts in the wrong kin memory, tries three wrong choices, switches too late, and exceeds the action slack. At task 170 same pattern. This suggests in-task switching speed is now a bottleneck; Sonnet's faster kin switching needs a controlled retest in combination with corrected routing/retention before any retention decision.

Fast-switching controlled result, seed 72001, 8 worlds x change/alternate, raw `route-xvi-72001-1-fast-followretfast-combinedretfast.jsonl`:
- fast (QUICK in-task + LEAD between kin): A1 .833, A2 14, A3 .986, A4 .875, A5 1.0, false 0; all six pass. This exactly reproduces the prior Sonnet seed-72001 A4.
- followretfast: A1 .833, A2 14, A3 .986, A4 .854, A5 1.0, false 0; all six pass, but lower than fast. Per-family: fixes beta (1.0 vs .833) but costs k3 (.667 vs 1.0); g7 remains .5 because its two memories arise through search/adoption (`new`) and are not recorded as kin.
- combinedretfast: A2 16 and A4 .812, so consult/reuse in this combination fail and are not candidates.
- fast alone per family: alpha1 beta.833 s2 1 g7.5 k1/k3 1 k5/f6 .833.

Important audit reread: Fable's correction 1 says a **verified** choice of home failed and the kin memory **explains** the task. Current `Following` is broader than that: it inspects settled single choices in the unverified view and only requires classification not BAD. This must be treated as a broader alternative, not the exact correction. A strict variant still needs testing: use home core/established answers and require the kin classification to be clean/explaining. Correction 3 as implemented does use established core only.

New implementation flags after the first fast run: `SWITCH` (in-task QUICK only), `SWITCH_LEAD` (LEAD between tasks), `SWITCH_ALL` (quick evidence across all memories; risky test only), and `ADOPT_KIN` (records scratch/adopted memory lineage when it was filed while leaving another memory; lineage only, no merge). `Fast` = SWITCH+SWITCH_LEAD, matching Sonnet. `FastKin`/`FollowRetainedFastKin` add adoption lineage to cover the g7/f6 search path. Interaction classes FollowFast/RetainFast and Kin versions exist but are not yet tested.

Prior existing raw switch rows show high seed variance in A4: 72001 .875, 72002 .854, 72003 .833, 72004 .792, 72005 .688, 72007 .813, 72008 .875, 72009 .917. A single passing seed is not enough. Hard-seed focused run currently launched: alternate only, seed 72005, arms fast/followretfast/fastkin/followretfastkin, output `focus-xvi-alpha-beta-s2-g7-k1-k3-k5-f6-fast-followretfast-fastkin-followretfastkin-72005.jsonl` and log `focus-xvi-72005.log`.

Housekeeping: existing `stage18c/dev_near.py` was accidentally overwritten during tooling work, then restored from HEAD and minimally extended so its original b/c/branch/switch interface is preserved while routing arms can be passed through `dev_route.make`; optional fifth arg set-index restricts world sets for small development runs. Do not commit accidental `nul` or empty killed-run files; `nul` and empty `route-xvi-72001-1-branch.jsonl` were removed.

Strict correction-1 variants now exist but are untested: `followexact` (`FollowingExact`) and `frfexact` (`FollowRetainedFastExact`). They use home's established core rather than unverified view and require kin task classification "clean". Current broader `follow` results are an alternative, not exact Fable correction 1.

Hard-seed focused result, seed 72005 alternate only, raw `focus-xvi-alpha-beta-s2-g7-k1-k3-k5-f6-fast-followretfast-fastkin-followretfastkin-72005.jsonl`:
- fast .688 pooled (same numerical pattern as archived Sonnet switch raw for this seed), mean success 163.4, memories 2.125.
- followretfast .771, success 166.4, memories 2.25.
- fastkin .708; adoption lineage only helped k1 (.5 -> .667).
- followretfastkin .792, success 166.6, memories 2.25. Per family: alpha/beta .833, s2 .5, g7/k1 .667, k3/f6 1, k5 .833. Improvement is real on this hard seed but still below .85.
- follow/retention helps alpha,beta,g7,k5 but hurts s2. Strict exact correction-1 test on s2 (`focus-xvi-s2-branch-fast-followretfast-followexact-frfexact-72005.jsonl`): branch .667, fast .667, broad followretfast .5, exact follow without fast .333 (only 2 follow events), exact+retention+fast .5. Exactness did not solve the s2 cost.

New experimental alternative implemented but not yet tested: `RETAIN_GROW`. Instead of marking retained kin tasks `earlier` forever, it preserves their original pending classification across leaves. `ambiguous`/old `earlier` still cannot establish; clean/silent/surprising tasks may establish later only through the unchanged STREAK/hindsight/rival-ruled-out bar. This tests whether the never-establish rule is too conservative for kin memories. Classes `growfast` and `growfollowfastkin`; focused seed-72005 run in progress.

Retention-growth and stricter-lead results, seed 72005 alternate:
- growfast .667; growfollowfastkin .771. Letting retained kin tasks keep their original classification did not improve on never-establishing retention (followretfastkin .792) and reduced k5. No false facts in these rows, but no benefit; not a candidate on current evidence.
- frfkinlead (requiring a LEAD fit margin before follow) .729. It reduced some follow events but did not fix s2 and cost beta/g7/k3; not a candidate.
- Therefore the best hard-seed arm so far remains followretfastkin .792: broad follow + never-establishing retention + fast kin switching + adoption lineage. This is still not defensible as solved, but is a measurable improvement over fast/Sonnet .688 on the hardest examined seed.

Next diagnostic: `dev_gap.py` reproduces Fable's "is every needed changed choice held somewhere" probe for fast vs followretfastkin on seed 72005.

Recommended continuation order after this diagnostic:
1. Read `gap-fast-72005.log` and `gap-followretfastkin-72005.log`; decide whether residual failures are knowledge gaps or switching/selection failures.
2. Run `diagnose_route.py` once and save `dev/diagnose-route.json`; then mark independent diagnosis verification complete.
3. Run the failed XVIII-b lifetime for the best arm and branch/fast controls (`python -m stage18c.dev_route failed 3 branch,fast,followretfastkin` from `Project-Baby`); compare false facts and D success. Do not register anything.
4. Run a one-set/one-seed look-alike smoke only if a candidate emerges: `python -m stage18c.dev_near 1 3 branch,fast,followretfastkin 0.45,0.6,0.75 0` (uses restored original dev_near plus routing arms).
5. Do not launch the full multi-seed Stage XVI/XVIII-b campaigns in cloud without owner approval; write exact Fan Diesel commands in the final report/PR.
6. Clean experimental class explosion before PR: keep only evidence-backed candidate and controls, or clearly label all as development arms. Preserve Sonnet/DeepSeek files unchanged.

Gap diagnostic, seed 72005 (`route-gap-fast-72005.json`, `route-gap-followretfastkin-72005.json`):
- fast: when every needed changed choice was held somewhere, 22/25 first-affected tasks solved; when some were unknown, only 11/23.
- followretfastkin: 24/25 when held, 14/23 when unknown. It improves use of partial knowledge and moves home much more often (34 vs 8), but the number of rows with missing needed rules is unchanged (23/48). Thus residual failure is still mostly missing memory content, not switching speed.
- Key inference: follow often does not trigger when home is merely silent rather than holding a failed wrong choice, so experience still is not routed into the memory that actually acted. A justified broader alternative to test next: let the explaining kin memory take the task whenever it was used to the end and explains it better, even without a failed settled home choice. This goes beyond Fable's conservative correction and must be called that.

OPEN ROUTING BREAKTHROUGH, seed 72005 alternate (`focus-xvi-alpha-beta-s2-g7-k1-k3-k5-f6-openfrfkin-72005.jsonl`):
`openfrfkin` = follow even when home was merely silent (FOLLOW_SILENT) + never-establishing retention + fast kin switching + adoption lineage. Pooled A4 .9375, mean success 168.875, memories 2.125, false 0. Family returns: alpha .833, beta 1, s2 1, g7 .833, k1 1, k3 1, k5 .833, f6 1. Follow events are frequent (8-32 per lifetime). This is the best candidate mechanism so far, but it is broader than Fable's conservative correction and must be justified as such. Required before candidate claim: seed-72001 all six rows; at least one other hard seed; failed lifetime; look-alikes; changed-rule backtest; unchanged-world exactness; memory/forgetting.

Seed-72001 validation of openfrfkin, full Stage XVI controlled rows (`route-xvi-72001-1-openfrfkin.jsonl` and gz): A1 first30 .826 pass, A2 needed 14 pass, A3 late .957 pass (close to .95), A4 on_return .958 pass, A5 unaffected 1.0 pass, A6 false knowledge 0 pass. 315 follow events over 16 lifetimes; 15 branches, no reuse. This is a strong development result on one used seed, not a formal result.

A stricter untested variant `openclean` exists: open-home follow but require the acting kin memory's classification to be "clean" rather than merely not BAD. It may reduce follow churn; test before choosing.

At 02:24 cloud time the failed-lifetime command `python -m stage18c.dev_route failed 3 branch,fast,openfrfkin` was still running after about 8 minutes with no incremental output. If it does not finish promptly, treat it as too heavyweight for cloud, stop only those known child processes if necessary, and move this check to the Fan Diesel command list instead. Do not kill unrelated processes.

The cloud failed-lifetime attempt was stopped after about 12 minutes because it produced no incremental output and is too heavyweight for this environment. Only the session's own experiment shell was terminated; no unrelated process was touched. This check must be run locally instead.

Currently running: hard-seed seed-72005 alternate-only comparison for `openclean` (open-home routing but requiring the acting kin memory to classify the task clean). Output targets `focus-xvi-72005-openclean.log` and the corresponding focus JSONL.

Openclean hard-seed result (`focus-xvi-alpha-beta-s2-g7-k1-k3-k5-f6-openclean-72005.jsonl`): pooled .896, mean success 167.125, memories 2.25, false 0, 111 follows. It passes .85 on this seed but is worse than openfrfkin .9375, especially alpha .667 vs .833 and g7 .667 vs .833. Therefore openfrfkin is currently the preferred candidate mechanism despite broader routing.

Now running decisive small multi-seed check: openfrfkin alternate-only all 8 worlds on seeds 72004 and 72007. Compare with archived Sonnet switch A4: 72004 .792, 72007 .813. Output `focus-xvi-open-72004-72007.log` / corresponding JSONL. If candidate does not clearly exceed those, stop and reassess rather than tuning further in cloud.

Multi-seed openfrfkin validation (`focus-xvi-alpha-beta-s2-g7-k1-k3-k5-f6-openfrfkin-72004-72007.jsonl`):
- 72004 pooled .917 (archived switch .792), mean success 169.6, false 0, memories 2.0. Family: alpha1 beta1 s2/g7 .833 k1/k3/f6 1 k5 .667.
- 72007 pooled .875 (archived switch .813), mean success 167.8, false 0, memories 2.125. Family: alpha .833 beta/s2/k1/k3/k5 1 g7 .333 f6 .833.
- Together with seed 72001 .958 and 72005 .9375, development A4 is strong, but this is still not formal and seeds are used/tuning.

Candidate interpretation to defend or reject: no memory merging; fast evidence switching; lineage links both branch-created and search-adopted memories; open follow routes each completed task into the explaining kin memory even when home was merely silent; retention keeps agreeing unverified tasks in their own memory but marks them `earlier` so they never establish. Reuse and consult remain rejected on current evidence.

Changed-rule smoke backtest, alpha->changed alpha->beta->changed alpha, seed 72001 (`focus-back-alpha-beta-72001-branch-fast-openfrfkin.jsonl`): branch, fast and openfrfkin all solved 5/5 first affected returns and 30/30 overall in the final 30-task return; each used 3 memories. This is only one pair/seed, not the full back row. Openfrfkin had 44 follow events, so routing churn must still be examined in look-alike worlds.

Now running one-set/one-seed near-world smoke at 75% agreement: `python -m stage18c.dev_near 1 3 branch,fast,openfrfkin 0.75 0`, output `near-open-smoke.log` and `near-branch-fast-openfrfkin.jsonl/txt`. Full 45/60/75 all-set evaluation remains a local heavyweight command.

Near-world smoke, one set/seed, 75% requested agreement actual .73 (`near-branch-fast-openfrfkin.jsonl`): no false established facts and A preserved in all arms (A acting 1.0). Branch/fast D success .717/.725 and D as-she-acts .750. Openfrfkin D success .708 but D as-she-acts only .500. This is a real look-alike regression, probably from treating search-adopted memories as kin and open-routing across them. Test `openfrf` (same but without ADOPT_KIN) before deciding whether adoption lineage is worth its k1 benefit.

Candidate integration added: `Candidate = OpenFollowRetainedFastKin` alias; `stage18c.study compare` now accepts learner name `candidate` for the full XVIII-b comparison harness.

Near isolation results: adoption lineage is not the cause of the look-alike cost. `openfrf` without ADOPT_KIN has the same D-as-she-acts regression (.500) as openfrfkin. `openclean` also remains .500. Thus the cost comes from moving home/routing tasks too readily between branched kin, not merely adoption links or silent-task follow events.

New alternative implemented: `storeretfast` / `storeretfastkin` (`STORE_ACTING`). Instead of moving home to the acting kin memory, it lets ordinary memory selection happen and additionally writes the completed task into the explaining kin memory (unverified, ordinary verification bar). The goal is to fill memory gaps without the home churn that appears to harm look-alike worlds. Near smoke running first; hard-seed A4 still needed.

Store-routing near smoke: `storeretfast` preserves the branch/fast look-alike behavior at 75% agreement: D success .725 (slightly above branch .717 in this single run), D acting .750, A acting 1.0, no false facts. This supports the hypothesis that storing into the acting kin memory without moving home avoids the harmful churn. Note this first run used the initial implementation that captured `learned` before the ordinary update; the implementation has since been corrected to replay into the current memory after the ordinary update, so rerun before relying numerically.

Now running hard-seed seed-72005 alternate test of `storeretfast` and `storeretfastkin`. If A4 remains high, store-routing is a better candidate than open-follow because it addresses the missing-memory cause without the observed look-alike regression.

Store-only hard-seed result (`focus-xvi-alpha-beta-s2-g7-k1-k3-k5-f6-storeretfast-storeretfastkin-72005.jsonl`): storeretfast .625, storeretfastkin .646. Despite 133/140 store events, A4 does not improve. Interpretation: storage alone is insufficient because Baby must rediscover the right memory from the wrong home at the start of too many tasks; moving home is behaviorally important. Near benefit of store-only therefore does not make it a candidate.

New hybrid implemented: `hybrid` (`HybridRetainedFastKin`) stores into the acting kin memory, but moves home only when the current home has negative fit. Rationale: routing should correct a failing memory, not churn whenever two look-alike memories merely differ slightly. Test hard seed and near smoke.

Hybrid negative-gate result: .667 pooled, only 24 follows, so it is too conservative and loses the open-routing benefit. Not a candidate.

Follow-margin results on hard seed 72005 (`focus-xvi-alpha-beta-s2-g7-k1-k3-k5-f6-openturn-openquick-72005.jsonl`):
- openquick (margin QUICK=.3) is effectively the same as zero-margin openfrfkin: .9375, 133 follows.
- openturn (margin TURN=1.5) keeps almost all benefit: .917, mean success 168.1, memories 2.25, false 0, only 76 follows (43% fewer). Family: alpha/g7 .833, beta/k5 .833, s2/k1/k3/f6 1.
Openturn is now the preferred variant if it reduces the look-alike cost; near smoke running. `openaccum` (accumulated rival lead) exists but is untested.

Near margin/correction smoke results at 75% agreement:
- openturn remains D-acting .500, so reducing follow events does not fix the look-alike cost.
- consult alone: D success .742 (best so far vs branch .717), D acting .750, no false facts. This supports Fable's correction 3 in its intended near-world setting, though one run is weak evidence.
- reuse alone: same as branch (.717/.750); no reuse benefit observed.

New test: `openturnconsult` = openturn + correction 3. Hard-seed A4 running. If it preserves A4 and restores near D-acting, it becomes preferred; if not, the open-routing/near tradeoff remains unresolved and must be reported rather than hidden.

openturnconsult hard-seed result: .792 pooled, mean success 165.5, false 0. Although follow count is the same 76 as openturn, adding consult costs alpha/g7/f6 and is not acceptable for Stage XVI. Correction 3 remains useful evidence in the isolated near-world setting but cannot be bundled as implemented. Do not use combined consult in the candidate.

openaccum hard-seed result: .875 pooled, mean success 168.1, false 0, 52 follows. This confirms that requiring accumulated superiority reduces follow churn while retaining much of the benefit, but it is below openturn's .917 on this one tuning seed. It remains a possible compromise if its near-world behavior is materially better.

New hypothesis under test: retained `ambiguous` tasks may contaminate look-alike incompatible memories because those actions were taken from another memory and are uncertain. `openturnsafe` is openturn except kin retention drops ambiguous entries. Hard-seed A4 running; if performance survives, compare near behavior.

Important hard-seed result: `openturnsafe` (drop retained ambiguous tasks) keeps openturn performance: .917 pooled, mean success 168.5, memories 2.125, false 0, 77 follows. This supports the contamination hypothesis and makes openturnsafe the current preferred candidate pending look-alike behavior.

`openaccum` near result: D acting .550, only marginal improvement. Accumulation does not solve the look-alike cost.

`openturnsafe` near result: D acting .550, so dropping ambiguous retention does not fix look-alike behavior despite preserving A4. The remaining cause is probably one-off task-fit noise moving the settled home memory, not retained uncertain content.

New principled test: require the same explaining kin memory to win on consecutive finished tasks before the settled home follows it. In law alternation the correct kin should win repeatedly; in a look-alike world occasional overlap should not suffice. `openturnsafe2` uses a streak of two.

Streak results:
- `openturnsafe2` hard seed: .854 pooled, mean success 166.6, false 0, 28 follows. It barely passes the A4 bar and loses most of the margin.
- `openturnsafe2` near: D acting still .550. One-off follow churn is therefore not the main cause.

Current diagnosis of the look-alike cost: the follow path bypasses the ordinary ambiguous write into the settled memory. In a stable near world, tasks temporarily explained by A are not recorded at all in D, so D's active memory loses experience it would normally keep as never-establishing ambiguous knowledge. `openturncopy` tests preserving that ordinary ambiguous write in the left memory while also routing the task into the explaining kin memory.

`openturncopy` hard-seed result: .833 pooled, mean success 165.0, false 0. Copying followed tasks back into the left memory as ordinary ambiguous experience does restore missing experience in principle, but it reintroduces enough cross-law contamination to fail A4. Not viable as written.

Trace comparison on the first near set shows both branch and candidate end in memory 3; the regression is not simply wrong final home. Candidate probes more often act from memory 0 (A), so the problem is memory selection/content interaction during frozen action. Next test: only allow open-follow when the current home memory is actively disputed by the task (foreign/mismatch/surprising), not merely silent or clean. This is broader than Fable's exact failed-choice test but narrower than silent-open following.

`openturndispute` fails A4 badly (.771); requiring the home memory to be actively contradicted is too conservative.

Promising compromise: `openturnlimit1` allows open-follow only while the settled memory's task fit is below 1.0. Near result improves to D acting .650 and D success .742 (vs .550/.708 for openturn, branch reference .750/.717 in this one run). This suggests the decisive distinction is stability of the current memory rather than ambiguity retention or one-off follow churn. Hard-seed A4 is running.

`openturncopyclean` near result: D acting .450, even worse. Selectively copying clean followed tasks back into the left memory increases harmful interference rather than repairing the near-world regression. The missing-write hypothesis is rejected; both copy variants are negative controls.

New focused protection: do not open-follow away from a still-young memory when that memory cleanly explains the task. This should let a new near world mature while still allowing returns to previously valid law memories. `openturnyoung` implemented.

`openturnnoclean` is the first credible compromise: hard-seed A4 .875, mean success 167.9, memories 2.125, false 0, 63 follows; near improves to D acting .650 and D success .742. Rule: if the settled memory cleanly explains a task, that task is not evidence for a rival kin memory; ordinary ambiguous handling is left intact. This is epistemically motivated, not merely a tuning hack. It is now the leading candidate, subject to multi-seed near and full checks.

Changed-rule retention smoke for leading candidate (`alpha`/`beta`, seed 72001): first five affected tasks back 5/5, all affected back 1.0, all 30 back 1.0, 3 memories, no false facts reported by this harness. Candidate retains the changed rule in this focused check.

Candidate alias now points to `OpenTurnNoCleanHome`. A three-seed near comparison against branch is running; because near lifetimes are expensive, this is a small cloud smoke only, not a substitute for the full local audit.

Important context from the preserved baseline near evidence: branch D-acting at 75% agreement varies .55-.95 across seeds/sets, mean .711 (18 rows). Thus a single .650 candidate result is not by itself proof of regression. The first same-seed comparison was branch .750 vs candidate .650, a two-probe difference; the three-seed comparison now running is the appropriate small check.

Operational correction: one cloud command initially used `dev_route xvi` with the arguments in the wrong order, which would have been an unapproved large run. It was stopped immediately before any row completed; the accidental empty partial file was removed. No unrelated process was touched. The correct interface is `xvi <seed-count> <workers> [arms] [first-seed]`.

Full Stage XVI seed 72001 for `openturnnoclean`: all six checks pass. first30 .826, needed-to-90 14, late .986, on-return .896, unaffected 1.0, false knowledge 0; all 16 rows used more than one memory. Raw: `route-xvi-72001-1-openturnnoclean.jsonl` and gz.

Three-seed near comparison on the first world set: branch D success .775 / D acting .817 / D established-alone .383; `openturnnoclean` .725 / .600 / .250. No false facts. This is still a look-alike regression, concentrated in seed 990102 (branch .700 acting vs candidate .300). Therefore `openturnnoclean` is not yet a defensible final candidate despite passing Stage XVI.

Indexed trace shows harmful near-world excursions are short: the young D memory is silent for one task, home follows to A, then a mismatch brings it back after 1-4 tasks. In true law alternation the correct memory should remain explanatory for a whole stretch. A three-consecutive-task confirmation (`openturnnoclean3`) is under test as a way to reject these short false excursions without hard-coding the ten-task test schedule.

Key near result: `openturnnoclean3` (three consecutive explanations before home follows) reaches D acting .750, D success .733, false 0 on the first near seed. This matches the branch reference .750 acting and slightly exceeds its .717 D success in the same one-seed smoke. This is the first balanced mechanism. Hard-seed A4 is decisive and running.

`openturnnoclean3` fails the decisive hard-seed test badly: .667 pooled, mean success 161.6, only 3 follows. Three consecutive wins are too strict because genuine law alternation is noisy; the correct kin does not always win three consecutive end-of-task comparisons even when fast switching uses it successfully. Rejected.

Next and final gating test in this line: accumulated rather than consecutive evidence, combined with the no-clean-home epistemic guard (`nocleanaccum`). This uses the existing rival-accumulation machinery instead of a rigid streak.

`nocleanaccum` near remains .650; the existing rival-accumulation signal is not sufficient. `nocleanwindow` (three supporting kin tasks within five opportunities, clean-home tasks excluded as non-evidence) improves the first near case to D acting .700 and D success .742 with false 0. Hard-seed A4 is running. This is the final persistence gate being tested; if it fails, the honest result is the `openturnnoclean` tradeoff rather than further tuning.

`nocleanwindow` fails hard-seed A4 at .667, despite near .700. No further persistence tuning is justified: consecutive/windowed persistence strong enough to protect look-alike memory also blocks genuine noisy law-alternation routing. This is now a documented negative result.

Failed-P6 lifetime audit harness: branch false tasks 0, D alone/acting 1.0, success [111,109,109,120,104]; `openturnnoclean` false tasks 0, D alone/acting 1.0, success [111,109,106,120,94]. It preserves the central XVIII-c false-knowledge fix, though the last visit is 10 tasks lower in this one lifetime. Interesting: no follow events occur in this lifetime, so this is baseline branching behavior plus inert routing machinery there.

Current candidate remains `openturnnoclean`: best Stage XVI balance, but with a disclosed look-alike regression. It is a development candidate for review, not a registration-ready claim.

Near-alternation smoke (A90,D30,A30,D30,A30): branch success [83,23,30,22,29], memories2, D alone/acting .05/.15, false0; `openturnnoclean` success [83,23,30,22,30], memories3, D alone/acting .25/.05, false0, A alone/acting 1.0/1.0 for both. Both are poor at acting D in this merge-punishing probe; the candidate knows more D from established memory but acts less from it. This remains unresolved and needs the full local probe before any registration decision.

Reproduction/local command file written: `dev/CANDIDATE_REPRODUCE.md`.

Validation update:
- Unit tests: 11/11 OK (825s under load).
- Multi-seed hard-set Stage XVI for `openturnnoclean`: seed 72004 pooled .917, mean success168.5, false0; seed72007 pooled .854, mean success167.4, false0. Weakest families: k5 .667 on 72004, g7 .333 on 72007. This meets .85 on both used tuning seeds, though 72007 has no margin.

Final cloud position: `openturnnoclean` is the evidence-backed development candidate. It is not registration-ready because the look-alike cost is unresolved and full local checks remain. No fresh worlds, registration, formal evaluation, or promotion.
