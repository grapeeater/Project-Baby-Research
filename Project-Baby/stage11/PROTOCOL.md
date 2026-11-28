# Stage XI protocol: Toddler to Child

Committed **before the Child learner, the third family or any run existed**. Source:
`stage9/SONNET_HANDOFF.md` ("Toddler to Child") and the owner's priorities. The owner approved the
added gates (C4-C6) and the sealed author before registration. No gate is added after the final run.

## Worlds

Targets show three attributes (0-3 each) and a dial 0-2. One action: apply a choice 0-3 to a target.
It advances if the choice is right for that dial step and all prerequisite targets are complete.
Interface and shared generator: `env.py`. The learner is told only this interface: not which
attributes matter, how they combine, or what makes one target another's prerequisite.

Three families: `alpha` and `beta` written by the implementation session; `sealed` written by a
separate agent against `env.py` without seeing the learner. The implementation session does not read
`sealed` before the learner is frozen and committed, and never runs it in development.

## Lifetimes

Learning goals need 1-3 linked targets, with two other targets present. An episode ends when solved,
when the agent stops, or after 80 actions. **Success** is solved within shortest + 2 actions.

| Condition | Laws |
|---|---|
| `stable` | A for 150 episodes |
| `change` | A 0-89, B 90-179 |
| `alternate` | A 0-59, B 60-119, then blocks of 10: A B A B A B (120-179) |

Frozen probes (copy of the learner, no learning, budget shortest + 2):

- after `stable`: 20 `compose` (goals needing 3, 4 or 5 linked targets) and 20 `trap` (the same with
  a distractor sharing two attribute values with a needed target). The set of needed targets in a
  probe is **checked never to have been the needed set of any training episode** of that lifetime.
- `change`: 20 `unaffected` tasks (no needed target has a changed choice), before and after.

Arms on identical tasks: `baby`; `blank` (erased before every episode); `conventional` (one context);
`ablated` (baby without the integrated change-detection belief, switching only on contradiction).

Development lifetimes 30001-30012 (`alpha`, `beta` only). Final lifetimes 40001-40024, all three
families, run **once**.

## Gates (all must pass)

95% intervals: bootstrap over 24 lifetimes (10,000 draws, seed 80000).

| Gate | Requirement |
|---|---|
| C1 Composition | `compose` and `trap`: success at least 85% pooled; lower bound at least 80% for each family x category |
| C2 Retention | Each family: `unaffected` probes after the change at least 85% |
| C3 Unfamiliar rules | `sealed` family alone: `compose` and `trap` each at least 85%, lower bound at least 80% |
| C4 Conflicting memories | `alternate`, the six later switches, each family: a success within the first 3 episodes after at least 90% of switches. Every decision where retained contexts disagree is logged and counted in the report |
| C5 Integration | The change-detection belief (Stage IX idea: a hazard of change, memory of past worlds) is used by `baby`; pooled over families, `ablated` has more failed episodes than `baby` in `alternate` episodes 120-179: paired lower bound of the difference above 0 and at least 10% more |
| C6 Validity | C1-C3 count only if `blank` is under 50% on the same family and category |
| C7 Integrity | Independent replay agrees; every stored rule is checked against the actions actually logged and the law then in force, with none false; probe novelty verified; Stage IX and X tests pass; peak learned memory under 16,000,000 bytes; recorded in the report whether the final run was issued once |

## Reporting and promotion

Report all gates and limitations, including conventional results. Then submit to a Fable agent for
independent audit. **No promotion is declared by the implementation session.**
