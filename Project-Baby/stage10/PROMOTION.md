# Project Baby: Toddler promotion

**Owner decision.** On 2026-11-28 the owner approved Baby's advancement to **Toddler**.

**Evidence.** All seven gates registered in [PROTOCOL.md](PROTOCOL.md) (`a69e3e6`, before the learner
existed) passed on final lifetimes 20001-20024, run from `515fcc2` and archived at `c378cfd`. See
[REPORT.md](REPORT.md) and the [independent audit](audit/AUDIT.md), which confirmed T1-T7 with its
own physics and recomputation and found no leak.

**Provenance of the audit.** A separate agent, launched and briefed by the implementation session.
It also read that session's local command log, so it was not fully walled off. Neither the log nor
the result files can rule out a run elsewhere.

**Limitations, preserved.**

- All learners were told the form of the rules: one visible marking decides; a prerequisite is "all
  targets with a marking value". After practice the law is fully identified.
- The one-context `conventional` learner also clears T1-T4. It is the same code, not an independent
  planner. The two families are close relatives. No new mechanism was tested.
- `combo` probes were mostly not new: 364 of 960 repeat a training scene; 274 are new chains (all
  solved).
- 4,118 learning decisions were made while two remembered contexts, each certain, disagreed. Baby
  acted on the current one. These were not in the report.
- The stored-rule consistency check is an internal check that the design largely guarantees.
- Probe sets are narrow; prerequisite structure never changes; "all targets with a value" was
  always one target.
- The Stage IX memory is preserved but not used by the Toddler learner. No stored multi-step
  procedures.
- The remaining audit findings (F5-F10) stand as written.

**Checkpoints.** The 192 final `baby` lifetime states are in `results/checkpoints/`, with SHA-256
hashes in [checkpoints.sha256](checkpoints.sha256).

**Reserved for later development.** Discovery of unfamiliar rule structures and integration of
previously acquired learning mechanisms.

This is a developmental classification. The evidence supports the registered claims and their limits.
