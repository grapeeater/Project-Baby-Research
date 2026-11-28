# Project Baby, Stage X: Toddler gate results

**All seven gates passed. No promotion is declared here.** (Later approved by the owner; see the corrections at the end.) Read "What this does not show" before
deciding what the pass is worth: the worlds are small, the learner was given the form of the rules,
and the conventional comparator also does nearly everything.

24 final lifetimes (20001-20024) per family and condition, run once from commit `515fcc2`. Gates
committed (`a69e3e6`) before the learner existed. The run took 25 seconds.

## Gates

| Gate | Result | Measured |
|---|---|---|
| T1 Generalisation | pass | `combo` and `layout` 100% in both families |
| T2 Composition | pass | 89% of 960 successful `combo` probes used relations learned in different episodes |
| T3 Adaptation | pass | episodes 50-59: `sudden` 100% both; `gradual` 99.6% both |
| T4 Retention | pass | `unaffected` after change 100%; `return` episodes 40-59 99.0% both |
| T5 Validity | pass | `blank` 0% on every generalisation and unaffected category, 13% and 6% on `return` |
| T6 Honest uncertainty | pass | 0 stored rules contradict their evidence |
| T7 Integrity | pass | replay agreed; Stage IV (31) and Stage IX (11) tests pass; peak memory 104,880 bytes |

Success means solved within the shortest solution plus 2 actions.

**Replay (`results/verify.json`):** 564,870 logged actions replayed with separate physics, 51,840
shortest solutions recomputed, 1,920 frozen probes reproduced from checkpoints, and all 576
lifetimes rerun from their seeds with identical logs.

## After a change

Means over 24 lifetimes. "Recovered" is five successes in a row.

| Condition | Family | Arm | Recovered | Failures before | Actions to recover | Failures after | Wrong-context errors |
|---|---|---|---:|---:|---:|---:|---:|
| sudden | bench | baby | 24/24 | 0.7 | 7 | 0.2 | 2.0 |
| sudden | yard | baby | 24/24 | 1.0 | 21 | 0.1 | 2.0 |
| gradual | bench | baby | 24/24 | 0.2 | 3 | 1.7 | 6.2 |
| gradual | yard | baby | 24/24 | 1.0 | 28 | 1.5 | 6.2 |
| old world returns | bench | baby | 24/24 | 0.2 | 1 | 0.0 | 1.3 |
| old world returns | yard | baby | 24/24 | 0.2 | 3 | 0.0 | 1.3 |
| old world returns | bench | conventional | 24/24 | 0.8 | 9 | 0.2 | 2.0 |
| old world returns | yard | conventional | 24/24 | 1.3 | 27 | 0.1 | 2.0 |

"Failures after" in `gradual` counts failures after the first apparent recovery, while the two laws
were still mixing.

**Remembered contexts help most when an old world comes back:** Baby then recovers with about an
eighth to a fifth of the conventional learner's failures and about a ninth of its actions. Success over `return` episodes 40-59 was 99.0% against 94.8% (bench) and 92.9% (yard).

## What this does not show

- **The task is easy for a learner told the form of the rules.** All arms were given that a rule
  depends on one of two markings and that a prerequisite is "all targets with some marking value".
  After enough practice the hidden law is fully identified, which is why the scores sit at 100%.
- **The gates do not separate Baby from a simpler learner.** `conventional` would also clear T1-T4.
  Only the absence of memory (`blank`) fails.
- **`conventional` is not an independent planner.** It is the same code limited to one context.
- **The two families are close relatives.** They differ in how an action is carried out (press a
  button, or take an item and use it), not in the kind of rule to be learned.
- **No new mechanisms were tested.** Held out: marking pairs, layouts and hidden laws. All 24 final
  laws per family are distinct and none appeared in development.
- **No stored multi-step procedures.** She learns one choice per dial step and plans over them.
- **Uncertainty was barely exercised.** During frozen probes no choice was ever in dispute.
  Disagreement is counted over choices only, not prerequisites. In learning she acted under
  disagreement 7,972 times against 70,706 settled decisions; she never stopped.
- **Contexts are picked, not weighed:** one is current, and a contradiction switches or copies it.
- **The Infant memory is preserved but unused.** Stage IX stores rule-size frequencies, which have no
  role in these worlds. This Toddler learner is a new component, not the same state grown further.
- **Earlier learners were not run on these tasks** as baselines; their interfaces differ.
- **Stage IX and IV were checked by their tests**, not by rerunning their formal studies.
- **No independent audit.** `verify.py` is separate code, written by the same session.

## How it was run and what changed

- Two owner-approved tightenings of the handoff: action budgets near the shortest solution, and the
  `blank` validity gate.
- Development found two defects, one in the world generator and one in the planner
  (`DEVELOPMENT.md`). The planner fix turned `yard` from failing to passing, on development seeds.
- Frozen probes are in addition to the 60 learning episodes. The largest lifetime used 2,789 of its
  12,000 actions.
- Worker CPU time 133 s in total; slowest single decision 39 ms.

## Files

`results/summary.json`, one compressed record per lifetime and arm, final checkpoints for every
`baby` lifetime in `results/checkpoints/`, and `results/verify.json`.

## Corrections after the independent audit (2026-11-28)

Added after the owner approved Toddler promotion. The text above is unchanged; where it differs from
this section, this section is right. No gate or number in the gate table changes.
[Full audit](audit/AUDIT.md) · [Promotion record](PROMOTION.md)

1. **"Held out: ... layouts" is wrong, and `combo` was mostly not new.** The generator never excluded
   scenes seen in training. 364 of 960 `combo` probes repeat a training scene of that lifetime
   exactly, and 686 have a needed chain already solved in training. Baby solved all 274 new chains.
   No layouts were held out separately from marking pairs.
2. **Disagreement between contexts was not reported.** In 4,118 learning decisions two retained
   contexts were each certain and named different choices (sudden 1,109; gradual 1,454; return
   1,555). She acted on the current context every time and never stopped or sought evidence.
3. **The T6 check** compares rules with their own evidence; contradicted rules are deleted with their
   evidence, so zero violations is expected by design. The auditor's checks against logs and hidden
   laws also found none.
4. **Probe sets are narrow:** 5-6 distinct `layout` scenes per world (three of four held-out pairs
   tested), 5-9 `unaffected` scenes per world.
5. **Missing figures:** Baby missed the tight budget on 1,003 of 11,520 learning episodes. During
   gradual mixing (episodes 20-39) she succeeded on 92.3% (bench) and 87.7% (yard). A stricter memory
   count is about 195,000 bytes.
