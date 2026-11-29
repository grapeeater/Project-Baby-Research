# Project Baby: Child promotion

**Owner decision.** On 2026-11-28 the owner approved Baby's advancement to **Child**.

**Evidence.** All nine gates H1-H9, registered in [stage13/PROTOCOL.md](../stage13/PROTOCOL.md) and
reused unchanged by [PROTOCOL.md](PROTOCOL.md) (`e2087ff`, before the fresh worlds existed), passed
on final lifetimes 90001-90012, run once from `54bf078` and archived at `5391ca0`. See
[REPORT.md](REPORT.md) and the [independent audit](audit/AUDIT.md), which confirmed every gate figure
with its own physics, reran all 948 lifetimes with no difference, and found nothing that invalidates
a registered requirement.

**The Child learner.** `stage14/learner.py` (`Testing`), on top of `stage13/learner.py` and
`stage12/learner.py`. Promotion took four attempts: Stage XI, XII and XIII each failed a registered
gate and were archived as failures.

**Provenance of the audit.** A separate Fable session, arranged by the owner, working from the
committed files and raw records. It did not run the study or the project's verifier. Its scripts and
outputs are in [audit/scripts](audit/scripts) and [audit/outputs](audit/outputs).

## What Child means here

In small text worlds of targets with three attributes, Baby learns from her own actions which targets
must be finished first and which choices advance them, including rules outside the Stage XII
language, and solves unseen multi-step tasks (6-10 actions). She adapts to an unannounced change,
keeps unaffected knowledge, recognises a returning law, says when she is not confident, and stores
nothing false.

## Limitations, preserved

**The Stage XIII defect is reduced, not removed.**

- After any failed action in an episode, every unproven belief above 0.5 is obeyed as if required.
  Unproven beliefs are obeyed about four times as often as they are challenged.
- `g7` seed 90012 ended with 96 wrong beliefs in all three conditions. She skipped all 10 chances to
  test them. The Stage XIII learner had that world right. It cost one probe; she was not confident on
  the affected probes. Seen in 1 of 64 `g7` lifetimes.
- The fix is confirmed where it was aimed: the four used failing lifetimes, and 60 unseen `f6` seeds
  (old learner faulty in 5, new learner in 0).

**The fresh worlds were only partly fresh.**

- Four of eight prerequisite rules are identical to used worlds: `g1` = `s3`, `g3` = `s2`,
  `g5` = `f5`, `g8` = `f8`.
- New reasoning was shown on one new form (`g2`, `g7`), 24 lifetimes.
- Most choice rules also repeat ones older families produce. The choice language is hand-built.
- Whether the four authors were independent cannot be checked; their instructions were not archived.

**How the gates were passed.**

- H1 passed with no margin (5 of 5 needed).
- H3 compares her with the Stage XII learner only on worlds that learner cannot express.
- H5 did not need the fix in this draw: the unchanged learner also scored 100%.
- H7 was passed by silence: she was confident on none of 1,440 probes in unreachable worlds.

**What the change cost** (against the Stage XIII learner on the same tasks).

| Measure | Stage XIII learner | Child |
|---|---:|---:|
| Late success after a change, reachable fresh worlds | 98.9% | 93.3% |
| Success in the first 30 episodes after a change | 74.7% | 50.2% |
| Failed actions per training episode | 0.27-0.47 | 0.75-1.03 |
| Probe success in `g5` (outside her language) | 85.6% | 59.6% |
| Probe success in `g6` (outside her language) | 89.6% | 69.2% |

- She now proves about ten times as many facts, so 13-52% of the true links in reachable-world
  probes were already proven. No probe repeats a training task.

**Scope.**

- "Reachable" means expressible by her own language with at most two conditions. `g4` and `g5` need
  more; `g6` is not expressible at all. Outside her language she scores 7-69%.
- Nothing is carried between different worlds. Tasks are short and fully visible.
- `learner.py` was edited after `g1`-`g8` were on disk and before the freeze, to match the registered
  wording. Disclosed; no sign the worlds informed it; not provable.
- Development results were not saved as raw files in Stages XIII or XIV.

**Checkpoints.** The 432 final `baby` lifetime states are in `results/checkpoints/`, with SHA-256
hashes in [checkpoints.sha256](checkpoints.sha256).

**Next.** [Recommendations for Adolescent](ADOLESCENT_HANDOFF.md).

This is a developmental classification. The evidence supports the registered claims and their limits.
