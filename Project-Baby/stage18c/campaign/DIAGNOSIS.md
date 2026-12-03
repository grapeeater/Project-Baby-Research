# What went wrong in the three development failures

## Cycle12 contamination

The affected old evaluation case was q5/q7/q8/q9, seed 99002, cycling q5, q7 and q8. The evaluator reports two false established facts from task 34 through task 288. It judges each memory against the visited world that best explains the combined contents.

- Tasks 13–24 were in q7. Baby adopted memory 1 on task 14, restoring observations 13 and 14 from the search. By task 24, memory 1 still had zero established choices. Task 22 recorded a choice on target (1,0,1) and observed target (1,1,0) advance after the first target completed. Its later verification supplied the q7 choice fact `["c",0,0,1,0,1,4]` and the prerequisite fact `["ry",1297]`.
- Task 25 began q8. The acting memory at its end was memory 0, while home remained 1. Advances in this task included choice 3 at step 0 for (0,2,3) and choice 2 at step 1 for the same target. The search fed the completed observations into its temporary scratch and into a working copy of memory 1. Baby acted from memory 1 in tasks 26–33.
- At task 33 the existing fallback treated 9 of 15 compared choices as enough to return to memory 1. Memory 1's cumulative score was -4.20 and scratch's was +14.22. This was a mistaken settlement, distinct from the later verification error.
- On return, tasks 25–33 were classified against the copy that had learned those observations. Tasks 25, 27, 32 and 33 were mismatches against the pre-search view. All nine were labeled clean against the updated copy. The code preserved prior q7 observations in the same pending list. Thus a temporary hypothesis was able to certify the observations that produced it.
- Task 34 added one more clean task and triggered the streak. Verification replayed tasks 22, 25 and 26 in memory 1, establishing 58 facts. The two q7 facts above were false in q8, the world closest to the combined memory. Against q7 the q8 facts in the same memory made the explanation materially worse. This is mixed storage and self-supporting verification, rather than false raw observations.
- V4 Pro's twin fix guards formation of new kin links after adoption. This path settled back to a young existing memory through a false alarm and never formed a new link at the crucial point. The mature memory choice-dispute guard also did not run there.

[Baseline settlement trace](cycle12-fixed-settlement-trace.jsonl) records observations, acting and settled memories, store operations, the return decision and verification replays. [Full baseline record](../dev/compare-fix-1/record.json.gz) covers the remainder of the lifetime.

## Look-alike worlds

In the paired q7/q8/q9/q10 example at seed 990102 and 60% requested agreement, both learners first adopted a memory for the new world on task 486. The fixed learner followed one-off action fits and sent home back to the original memory three times over the next few tasks. It eventually kept two new memories, neither of which established a choice by the end. Branching kept one new memory and established 112 choices. On the similar world the fixed learner answered 15% while acting and 5% from established knowledge alone, against 85% and 75% for branching.

This trace identifies premature commitment and poor storage continuity. It does not show that the observable histories were permanently indistinguishable. The tie-break trial tests whether exact equals in the choice version space can use established agreement from plausible memories. It changes the action preference and leaves verification alone. The early-adoption and accumulated-evidence trials separately test more stable memory assignment. The two specific probes are diagnostic samples, with the full nine-set baseline available for context.

[Paired actions and memory trace](near-route-trace.jsonl) · [Corrected learner dispatch results](near-corrected-dispatch.jsonl).

### Original-world regression in the combined candidate

The q9/q10/q11/q12 case at seed 990101 and 45% requested agreement reproduced the original-world drop from 100% to 40%. The candidate used original memory 0 at the start of 17 of 20 probes. Its working view then drove failed first choices on multiple probes, including targets (2,0,3) and (0,3,2), even where its own established copy took a different, successful first choice. It switched 26 times and recorded 100 failed actions. V4 Pro switched once and recorded six failed actions. Under established-only evaluation the combined learner solved all 20 original-world probes with one failed action.

This narrows the failure from initial context selection to the authority of unverified rules within a retrieved memory. After an unverified choice fails, the routing can switch to memories with weak positive or zero evidence simply because they have not yet contradicted the observation. The controlled follow-up gives a known established choice the first attempt unless observations in the same task already contradict it. It uses the same rule during training and during frozen probes, with no extra input.

A fresh local rerun on the same consumed seed isolated the cause. The distinguishing-choice rule by itself reproduced the combined learner's 40% acting score in the original world, despite 100% from established knowledge alone. The direct search settlement repair by itself matched V4 Pro's 100% in the original world and 55% in the similar world. That repair previously missed the Stage XVI recovery limit at 16 tasks. The distinguishing-choice rule by itself also reproduced the original cycle12 failure with two false facts. This separates the changed-rule retention gain and return-world regression from the contamination repair.

[Paired action-level trace](near-q9-original-loss.jsonl) · [Isolated counterexample reruns](isolated-counterexamples.jsonl).

## Changed-rule retention

The largest paired gap in the saved changed-rule result was f6/alpha seed 73001. After f6 changed, the fixed learner held 42 established choices in the updated memory, versus 64 under branching. The rule had been partly learned and retained. On return, branching settled directly on the updated memory and solved five of five affected tasks. The fixed learner initially settled on the old memory and switched repeatedly between the two, exceeding the action allowance in four of the first five affected tasks even though it could eventually finish those scenes. Early switches sometimes went to a memory with zero task fit. Churn before leaving also curtailed the accumulation of established knowledge. This is a combination of incomplete verification and misuse of retained knowledge during execution.

The fast-switch trial required a correct prediction from the destination. The accumulated-evidence trial restored the ordinary between-task settlement rule. The adoption trial disabled fast following while a newly adopted memory had yet to establish choices. These target different parts of the routing chain. None solved this specific changed-rule case. Prior retention-growth experiments already tried carrying clean labels across visits and did not improve old-law recall, so this campaign did not reuse that change as a fix.

[Paired changed-rule trace](back-route-trace.jsonl) · [V4 Pro baseline](../FIX_RECORD.md).
