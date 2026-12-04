# Project Baby: current development status

**As of the B′ campaign recorded 4 December 2026:** Baby remains **Child**, the owner-approved classification from [Stage XIV](stage14/PROMOTION.md). Stage XVIII-c has a completed candidate and development evidence; it has not been registered for a formal examination or approved for promotion. Stage XIX remains outstanding.

The protected B′ development baseline is `c9bb194`; `20a7ed4` is the subsequent documentation commit. B′ is implemented as `FixB2` in [stage18c/final/learner.py](stage18c/final/learner.py), layered on V4 Pro. It is a development candidate, not an independently certified graduation checkpoint. The earlier V4 Pro checkpoint `487df4f` remains preserved as `stage18c-deepseek-v4-pro-checkpoint`.

## What changed and what was observed

After a false alarm during a context search, the old path could judge an experience against a side copy that had already learned it. B′ restores the pre-search working view and processes each new experience in order through the existing settled path: judge, then learn. It changes that special path without adding a threshold or a new memory mechanism. See the [diagnosis](stage18c/final/DIAGNOSIS.md), [plan](stage18c/final/PLAN.md), and [campaign report](stage18c/final/REPORT.md).

On used worlds, the report records original-world losses of 3/54 → 0/54; matched eight-seed Stage XVI recovery of 14 → 13 tasks and old-rule recall of 90.9% → 91.7%; changed-rule return of 85.0% → 93.3% on the first five affected tasks; cycle12's maximum false established facts of 2 → 0; and 360/360 planning and preservation probes. P0–P10 passed the development comparison. The saved record replay had zero disagreements; 324/324 repeated lifetimes matched; 22/22 unit tests passed. These are campaign-reported results, not new tests for this documentation or a fresh independent certification. [Results and methodology](stage18c/final/REPORT.md#5-matched-baselines-and-candidate-results).

B′ does not solve all weaknesses: unfamiliar look-alike world acting was 58.8% in the panel, and cycle6 rapid-switch success was 67.1%. Memory-fit scoring and the working view remain coupled to action; rule representations and generalization are limited. [Detailed limitations](stage18c/final/REPORT.md#6-weaknesses-and-reproducibility-limits).

## Provenance correction

An earlier run resumed by experiment label after its learner changed, reusing old results. The saved three-seed 14-task V4 Pro claim was produced by an earlier learner, not the committed V4 Pro. The committed V4 Pro result is 16 tasks on those three seeds and 14 on the matched eight-seed pool. See the [resolved provenance note](stage18c/final/results/REPRO_NOTE.md). Earlier diagnostic reports and the [fix record](stage18c/FIX_RECORD.md) are historical records; where they conflict, use the later provenance finding for interpretation, without altering their original results.

## Evidence and next milestones

- [Child promotion and limitations](stage14/PROMOTION.md); [Stage XIV independent audit](stage14/audit/AUDIT.md).
- [XV–XVII independent audit](stage17/audit/AUDIT.md); [XVIII formal result](stage18/REPORT.md); [XVIII-b formal result](stage18b/REPORT.md). The two latter formal evaluations failed and remain failed.
- [Final Child campaign before B′](stage18c/campaign/REPORT.md); [diagnostic report](stage18c/diagnostic/REPORT.md); [B′ report](stage18c/final/REPORT.md); [audit brief](stage18c/final/AUDIT_BRIEF.md). Earlier audits apply to their own frozen versions.
- [Navigation and reproduction](README.md) and [plain-English architecture guide](ARCHITECTURE_GUIDE.md).

Fresh formal registration, examination and any promotion are separate owner decisions. Historical results, protocols, checkpoints and previous failures remain intact; previously used worlds are not fresh holdouts.
