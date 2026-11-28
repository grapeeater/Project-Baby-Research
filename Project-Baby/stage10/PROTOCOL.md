# Stage X protocol: Infant to Toddler

Committed **before the Toddler learner was written or any development run**. Source:
`stage9/SONNET_HANDOFF.md`. Changes from it are marked **[change]**.

## Worlds

Two text-only families. A scene has fixed *targets* with two visible markings (shape, colour) and a
dial 0-2. The goal is to bring named targets to 2.

- **bench:** four buttons. `press(target, button)` advances the dial if the button is right.
- **yard:** movable coloured items. `take(item)` then `use(target)` advances the dial if the held
  item's colour is right. A used item is consumed from the hand and can be taken again.

Hidden, per world: which marking decides the right button/colour at each dial step, and the table;
which marking decides prerequisites, and which targets must be complete before others move
(chains up to three targets). No agent is told any of this.

The world changes by swapping the right choice for two marking values at one dial step. Four marking
pairs are held out of all learning.

## Lifetimes

60 learning episodes. An episode ends when solved, when the agent stops, or after 60 actions.
**Success** means solved within *shortest solution + 2* actions. **[change: tight budget, approved by
the owner]**

| Condition | Laws over episodes 0-59 |
|---|---|
| `stable` | A |
| `sudden` | A 0-29, B 30-59 |
| `gradual` | A 0-19; 20-39 each episode is B with probability rising from 0 to 1; B 40-59 |
| `return` | A 0-19, B 20-39, A 40-59 |

Frozen probes (no learning, budget shortest + 2, run on a copy, in addition to the 60 episodes):

- `stable`, after episode 59: 20 `combo` (new combinations of learned markings, 2-3 dependent
  targets) and 20 `layout` (held-out marking pairs).
- `sudden` and `gradual`: the same 20 `unaffected` tasks (no changed marking value) before the first
  changed episode and after episode 59.

Probe actions count toward the 12,000 actions allowed per lifetime.

## Arms

`baby` (learned relations with several remembered contexts), `conventional` (learned action model and
planner, one context, revises in place), `blank` (the same learner, erased before every episode).
All get the same observations, actions and budgets. Prior structure given to all three: markings are
categorical; a rule depends on one marking; a prerequisite is "all targets with some marking value".

## Seeds and runs

Development: lifetimes 10001-10012 (use as needed). Final: lifetimes 20001-20024, every family and
condition, run **once**. Code is committed before the final run. Final run cap: two hours.

## Gates (all must pass)

95% intervals: bootstrap over the 24 lifetimes (10,000 draws, seed 80000).

| Gate | Requirement |
|---|---|
| T1 Generalisation | `combo` and `layout`: success at least 90% pooled; lower bound at least 80% for each family x category |
| T2 Composition | At least half of successful `combo` probes use two relations learned in different earlier episodes |
| T3 Adaptation | Each family: success at least 80% over episodes 50-59 in `sudden` and in `gradual` |
| T4 Retention | Each family: `unaffected` probes after change at least 85% in `sudden` and in `gradual`; `return` episodes 40-59 at least 85% |
| T5 Validity | **[change, approved by the owner]** T1 and T4 count only if `blank` succeeds under 50% on the same category and family |
| T6 Honest uncertainty | No stored rule contradicts its own recorded evidence (checked on the stored rules); decisions under disagreement are reported |
| T7 Integrity | Independent replay of every logged action agrees; Stage IV and Stage IX tests pass; peak learned memory under 16,000,000 bytes |

Beating `conventional` is not required. It is reported.

## Reporting

Report gate results. **The implementation session declares no promotion.** If gates fail, results are
preserved and diagnosed; the final seeds are not reused or tuned on.
