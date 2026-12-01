# Project Baby: development status and next assignment

Status as of 1 December 2026. This is a handoff, not a registration or a promotion decision. Baby remains **Child**. Stage XVIII-c is unfinished and has not been registered for formal evaluation; Stage XIX has not been run.

## Start here

Read the [repository README](../README.md) for the architecture and research history, [Child promotion](stage14/PROMOTION.md) for the current classification, and [Adolescent handoff](stage14/ADOLESCENT_HANDOFF.md) for the proposed development sequence. The [XV–XVII audit](stage17/audit/AUDIT.md) reproduced the reported results but withheld Adolescent promotion. [XVIII](stage18/REPORT.md) and [XVIII-b](stage18b/REPORT.md) failed their registered evaluations; XVIII-b failed P6 with one false established fact in one of 54 lifetimes. The original formal outcomes remain unchanged.

The learners are bounded, explicit rule and memory systems operating on structured observations in small text worlds, not a pretrained language model. The environments expose actions and outcomes; hidden evaluator laws must not be supplied to the learner. See the README and stage protocols for interfaces, accounting and controls. Stage XVIII-b separates established knowledge from hypotheses; the XVIII-c branching variant files disputed laws in related but separate memories rather than merging them. Inspect [branching code](stage18c/learner_branch.py), [development record](stage18c/DEVELOPMENT.md), [proposal](stage18c/PROPOSAL.md), [recovery record](stage18c/RECOVERY.md), and both [first](stage18c/audit/AUDIT.md) and [latest](stage18c/audit/AUDIT_2.md) audits. DeepSeek's branching checkpoint is `stage18c-branch-checkpoint`; subsequent Sonnet experiments are recorded in the history and development record.

## Findings and limitations

On reused XVIII-b lifetimes the branching learner's development comparison reports zero P6 false established facts in 54, replay agreement and 324 identical repeat runs; this is not an independent fresh formal evaluation. On a used-world changed-rule return test, first-five affected success was 0.925 for branching, versus 0.592 for XVIII-b and 0.454 for the earlier XVIII-c learner. These are conditional development results, not broad capability claims.

The remaining Stage XVI A4 regression is material: on the initial three tuning seeds, old-law-return success was 0.764 for branching versus the 0.85 requirement and 0.917 for XVIII-b. Sonnet's faster-switching variant reached about 0.83 pooled over usable tuning seeds, still below the bar, and reduced success in the previously failed lifetime; its full comparison, replay, repeat run and unit tests were not performed. Seed 72006 lacked an unaffected probe for k1. Look-alike worlds also showed a cost in D, and switching from birth remains weak. See the detailed measurements and limits in [DEVELOPMENT.md](stage18c/DEVELOPMENT.md).

Fable's [AUDIT_2.md](stage18c/audit/AUDIT_2.md) suggests missing choice rules, rather than switching speed alone, explain much of A4: experience collected while acting from another memory is not learned there when the settled `home` remains elsewhere. This is a limited diagnosis: one seed per learner, 48 swaps each, an approximate definition of held rules, and an XVIII-b comparison trace interrupted by out-of-memory. Extra branches of the same law also appeared in some lifetimes.

## Proposed next implementation assignment

These are Fable's hypotheses to test separately on used worlds, not changes already made or an approved protocol:

1. Let settled `home` follow a task to an explaining kin memory when a verified home choice failed and the task finishes using that kin, through the existing leaving step; learn the task there without lowering establishment standards.
2. Before filing a disputed stretch as a new branch, reuse an existing kin memory if it explains the stretch.
3. When the active memory is silent, try an established choice from kin as an action, without merging stored knowledge. Test the near-match cost.
4. Test the in-task QUICK change alone and drop it if it does not independently earn its place. Keep memories separate; merging risks false established facts in alternating near-match worlds.

Before proposing registration, isolate changes 1–4, check all six Stage XVI rows, and run the final learner's full XVIII-b comparison, replay and repeat run. Test near matches at 45%, 60% and 75%, including alternating A and near-match D, false established facts, D success and D established-only answers; set development thresholds on used worlds. Check changed-rule return, an unchanged world action by action, memory counts and forgetting. Seeds 72001–72009 are tuning seeds; reserve at least nine untouched seeds and define unusable-seed handling in advance. The owner decides thresholds and registration. Preserve original protocols, checkpoints and evidence; do not silently weaken gates or treat used worlds as fresh. Follow the resource limits and commands recorded in the stage documentation, and avoid repeating the out-of-memory failure.
