# Final Child development campaign

Baby remains **Child**. The recommended checkpoint is DeepSeek V4 Pro's `487df4f4ce063c68249a137c5cc7f0515b01fda7`, tagged `stage18c-deepseek-v4-pro-checkpoint`. The strongest experiment, EvidenceRouting, fixed the traced contamination and improved changed-rule recall and similar-world learning. It still made serious errors while using established knowledge in some original worlds, so V4 Pro remains the recommended integrated checkpoint. The already reproducible regression justified ending the larger comparison on this learner after a matched switching subset. The saved raw parts can be resumed.

## Baseline verified from the saved records

| Check | Devin's candidate | DeepSeek V4 Pro |
|---|---:|---:|
| Twin-world lifetimes with false established facts | 7 of 54 | 0 of 54 |
| Original-world answers after the first twin visit | 47.0% | 99.4% |
| Stage XVI recovery in the three-seed panel | 16 tasks in the local reproduction | 14 tasks |
| Stage XVI old-rule recall | 91.0% | 91.0% |
| First five affected changed-rule return tasks | 85.0% | 85.0% |
| Cycle12 lifetimes with false established facts | 1 of 54 (two facts) | 1 of 54 (two facts) |

The V4 Pro changed-rule recheck matched the standalone archive on all 24 complete rows, confirming 85.0%. A separate archived mixed batch labeled `fix,branch` has 81.7% for its `fix` rows and only seven matching visit histories. Its provenance is unresolved. It remains preserved and is excluded from the V4 Pro side of the before-and-after comparison.

V4 Pro's saved P0–P7, P9 and P10 rows pass the reused-world XVIII-b comparison. The 324 matching reruns and clean replay are recorded by DeepSeek in the fix record. This campaign inspected the saved scores and raw baseline evidence and reproduced the single cycle12 failure. It did not rerun all 324 baseline cases. The baseline record's SHA-256 is `b6279b778e2dc435dbe18e9bd949c18719eee28d238877f69e808eb09aa3b1c3`. Its maximum learned memory was 13,968,170 bytes, below the protocol's 16,000,000-byte ceiling.

## Changes tested

| Change | Measured benefit | Limitation |
|---|---|---|
| Block a disputed search from certifying the same observations | Removed both false facts in the traced 288-task cycle12 lifetime | Stage XVI recovery 16 tasks, over the limit of 15 |
| Apply the block only to a new unverified adoption | Also removed both false facts | Recovery 16 tasks |
| Verify only the clean suffix against the pre-search view | Also removed both false facts | Recovery 16 tasks |
| Adopt the better supported explanation instead of returning to the contradicted memory | Task 33 chose a separate memory, with no contaminated tasks and 20 knowledge-establishment events in the 288-task trace | Recovery 16 tasks |
| Require a correct destination prediction before a fast switch | Isolated a fast-switch mechanism | Recovery 17 tasks and 81.2% old-rule recall, below 85% |
| Break exact choice ties using established evidence from plausible memories | No reliable look-alike gain | On the hardest case acting accuracy fell from 15% to 10% |
| Protect newly adopted memories from premature following | All six pooled Stage XVI rows passed, including 14-task recovery and 91.0% old-rule recall. On two targeted look-alike cases acting accuracy rose from 15% and 30% to 70% and 75%. | g7 recovery worsened from 14 to 17 tasks. On the hardest look-alike case original-world acting improved from 70% to 75%, while branching achieved 100%. Established answers in the similar world fell from 5% to zero. Changed-rule retention remained 85.0%, against branching's 91.7%. |
| Require an observed successful choice that differs between the two memories before changing home | 95.8% first-five changed-rule return, above V4 Pro and branching. All six pooled Stage XVI rows passed, with 14-task recovery and 91.7% recall. | Two changed-rule cases regressed. k1/73001 fell from 5 of 5 to 3 of 5, and k5/73003 fell from 5 of 5 to 2 of 5. |
| Combine the direct settlement fix and the distinguishing-choice rule | Original 288-task cycle12 case clean and all six Stage XVI rows passed, with 14-task recovery and 91.7% recall. | The full changed-rule panel also reached 95.8%. Some original-world acting scores fell by 40 to 60 points. |
| Use ordinary accumulated evidence to settle between tasks | One targeted look-alike case improved to 75% acting and 50% from established knowledge alone | The other did not improve. Recovery 16 tasks. |
| Try an established choice before a provisional choice | On two original-world regression cases, acting accuracy rose from 40% and 45% to 95% each. | On a control, similar-world acting fell from 75% to 45%. Stage XVI recovery took 25 tasks and late accuracy fell to 93.4%, below the 95% requirement. |
| Try an established choice after a provisional failure, before changing memories | Original-world acting rose from 40% to 100% in one case and from 45% to 75% in another. | In the first case, similar-world acting fell from 85% to 75% and established-only accuracy fell from 70% to zero. The unrelated control was unchanged. |

The combined learner's Stage XVI recovery was 14, 17 and 13 tasks by seed, versus 14, 16 and 13 for V4 Pro. The existing requirement is pooled. Across seeds, alpha's old-rule recall dropped from 100.0% to 83.3%, while g7 recovery slowed from 14 to 17 tasks and its recall increased from 72.2% to 83.3%. The changed-rule return gains likewise vary by case.

The cycle12 path is a combination of mistaken settlement and self-supporting verification. The look-alike trace shows repeated relocation of the learner's home memory before it could verify rules there. In the changed-rule failure the learner retained some of the correct rules but alternated between its old and updated memories and exceeded the action budget. See the [exact observations and routing diagnosis](DIAGNOSIS.md).

## Broader look-alike, planning and stress checks

The early-adoption guard was then tested on a balanced 12-case subset at the three similarity levels. Correct answers while acting in the similar world:

| Requested agreement | V4 Pro | Early-adoption guard | Branching |
|---|---:|---:|---:|
| 45% | 78.8% | 86.3% | 86.3% |
| 60% | 43.8% | 68.8% | 77.5% |
| 75% | 42.5% | 42.5% | 70.0% |

The guard also improved established-knowledge answers at 45% and 60%. It brought no gain at 75%. No learner produced false established facts in these 12 cases. The original-world score was down 2.5 percentage points at 45% and was unchanged at 75%. The 60% mean improved despite the individually disclosed regression.

V4 Pro and the early-adoption guard each passed all 360 planning and preservation probes across two used Stage XVII worlds, including 16-plus-action planning, routes, dead ends, setbacks and paid looks. Each bought all 20 needed looks and zero of 20 unnecessary looks. This is a local preservation smoke test. The combined learner also passed 360 of 360 on those worlds. In the three alternating 75% look-alike cases, acting accuracy in the similar world went from 5%, 45% and 50% to 15%, 65% and 60%. In the first case its established-only accuracy dropped from 25% to 5%. All three preserved 100% original-world acting accuracy and had no false established facts.

On the exact failed cycle12 case, the direct settlement fix raised task success from 62.2% to 81.6% while eliminating the two false established facts. On the selected cycle6 case it matched V4 Pro at 46.5%. The early-adoption guard reached 60.4%. Both variants had zero false established facts in the selected cycle6, twin and protection cases. The early-adoption guard still had two false facts on the selected cycle12 case. The largest measured candidate memory in these focused stress runs was 12,033,829 bytes. This sample does not replace comparison-wide memory measurement.

The combined learner's full 54-case look-alike matrix improved acting accuracy in the similar world in 40 cases and tied in 14. All 54 finished without false established facts.

| Requested agreement | Similar-world acting, V4 Pro to combined | Similar-world established-only, V4 Pro to combined | Original-world acting, V4 Pro to combined |
|---|---:|---:|---:|
| 45% | 77.5% to 90.8% | 54.7% to 76.1% | 99.4% to 91.7% |
| 60% | 54.7% to 81.4% | 27.8% to 55.0% | 96.9% to 98.1% |
| 75% | 43.1% to 73.3% | 22.8% to 38.9% | 98.3% to 96.4% |

Branching acted correctly in the similar world on 88.3%, 81.1% and 71.1% of probes. The combined learner's original-world established-only score at 45% improved slightly from 99.2% to 99.7%. The acting loss therefore concerns use of the stored knowledge. In q9/990101 at 45% original-world acting fell from 100% to 40% while established-only accuracy remained 100%. In q9/990102 at 45% it fell from 95% to 45%. The q9/990101 75% case fell from 100% to 60% in the original world. These are material restrictions even though the similar-world averages improved.

On the worst traced case, Baby began 17 of 20 attempts in the correct original memory. Unverified rules inside that memory displaced established choices that still gave the right answer. Once the provisional choices failed, she bounced between memories with weak evidence and exhausted the action limit. She made 26 switches and 100 unsuccessful actions. V4 Pro made one switch and six unsuccessful actions. The rule that requires a distinguishing successful choice reproduced the 40% score on its own and also reproduced the two false facts in cycle12. The search settlement repair on its own matched V4 Pro on the original-world case and fixed cycle12, but recovery was one task over the Stage XVI limit. [Paired original-world action trace](near-q9-original-loss.jsonl) · [Isolated counterexamples](isolated-counterexamples.jsonl).

## Comparison and verification scope

The comparison ran all 108 ordinary lifetimes (54 learners and 54 wiped-memory controls) plus 75 switching lifetimes from the 216 scheduled. On the ordinary data, every P0–P7 lifetime check passed, with 97.8% on return to the original world, 97.4% in its first ten return tasks, 92.1% of the reference transfer gain and zero false established facts in 54 ordinary lifetimes. The 97.8% ordinary return measure is separate from the 91.7% Stage XVI old-rule recall measure. [Ordinary scores](compare-evidencerouting/initial-lifetimes-summary.json) · [Stage XVI scores](stage-xvi-summary.json).

On the same 18 held-over cases per switching schedule, both learners met the protection and twin thresholds. Neither produced a false established fact in those twin or protection runs. Original-world answers after the first twin visit were 100% for both on this subset. Cycle12 went from one lifetime with two false facts to zero, while task success rose from 77.9% to 78.7% and average established facts at the end rose from 350 to 352. Cycle6 task success rose from 69.6% to 72.8%, but the candidate established fewer than one persistent fact per lifetime on average there. The cycle6 result does little to show useful memory under fast switching. [Matched switching results](comparison-matched-switching.json).

Passive replay re-executed 94,644 learning tasks and 178,560 questions from the 183 completed runs with zero disagreements. Six independent reruns matched, including the diagnosed cycle12 lifetime and matched twin, cycle6 and protection cases. The repeat equality checks exclude the memory field and all six memory measurements also matched. Peak measured learned memory for EvidenceRouting was 14,483,315 bytes across the completed runs, against V4 Pro's comparison-wide 13,968,170 bytes and the 16,000,000-byte limit. The consumed world files matched the eligibility digests. The remaining 141 switching runs and 318 repeat checks were deferred when the original-world defect was isolated. The campaign makes no full P0–P10 or P8 claim for EvidenceRouting. [Case replay and repeat transcript](replay-completed.log) · [Reproduction and resumption commands](REPRODUCE.md).

All 15 unit and regression tests passed. Two harness issues were identified and corrected. An intended restriction on one search guard was not being called, so the early narrow runs actually repeated the broad rule. The original near runner also silently substituted branching for unknown learner names. Those mislabeled results are preserved with an explicit exclusion from the findings. The corrected near results use the named variants. See the [reproduction commands and raw evidence index](REPRODUCE.md).

Local RAM and existing workloads were checked before execution, with roughly 9 GiB available and 194 GiB of free disk. The main comparison process ran for about two hours and nine minutes before the bounded stop. No more than three Baby experiment workers ran at once. The stopped jobs were individually verified as campaign processes. The narrower established-choice retry already failed a look-alike control, so its Stage XVI attempt was stopped after 15 of 48 rows and is preserved as incomplete. The final primary comparison was stopped after the first three full switching sets and three additional completed schedules. Two empty files left by interrupted runs and the earlier empty diagnostic output are preserved as stubs. The saved evidence, earlier checkpoints and main branch remain in place.

## Readiness and remaining work

The unregistered Stage XVIII-c candidate is **not ready for an independent readiness audit or formal registration**. The evidence is available for independent review of the failure mechanisms. EvidenceRouting improved contamination, similar-world learning and changed-rule retention, and passed the pooled Stage XVI thresholds. Its look-alike controls exposed cases where Baby could answer correctly from established facts yet failed when actually choosing actions. Giving established facts priority globally hurt adaptation, and retrying them after a failure hurt knowledge retention in a similar world. Those failures block a credible replacement. No fresh examination material was opened, no formal registration or examination took place, and the criteria were unchanged.

The next design question is whether Baby can preserve separate established and provisional action explanations across a short ambiguous stretch, require distinguishing evidence before changing which explanation controls action, and keep the evidence that selected a memory separate from the evidence that verifies it. The traces establish the failure mechanism and the cost of the tested guards. They leave the broader design question open. A change to the fundamental memory representation or how it controls actions requires owner approval.

Stage XIX remains outstanding. The earlier independently audited results demonstrate their own learners' uncertainty handling, adaptation and planning. An integrated learner will need its own preservation checks, a defensible cross-world candidate and independent audit, then owner-approved registration and a fresh integrated examination. See the [requirement-by-requirement readiness record](READINESS.md).
