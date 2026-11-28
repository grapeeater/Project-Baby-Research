# Project Baby, Stage XI: Child gate results

**The gates did not all pass. C1, C3 and C7 failed. Child is not earned, and no promotion is declared.**

Final lifetimes 40001-40024 on `alpha`, `beta` and `sealed`, issued once by the implementation
session from commit `57ec89c` (2026-11-28, 12:53). 864 lifetimes. Protocol `3ce124b`; amendment to C5
in `AMENDMENT.md`, approved by the owner before this run.

## Gates

| Gate | Result | Measured |
|---|---|---|
| C1 Composition | **FAIL** | pooled 77.9% (needs 85%). `alpha` and `beta` 100%; `sealed` `compose` 33.5%, `trap` 34.2% |
| C2 Retention | pass | `unaffected` after change: `alpha` 100%, `beta` 99.8%, `sealed` 86.7% (lower bound 83.1%) |
| C3 Unfamiliar rules | **FAIL** | `sealed` 33.5% and 34.2% (needs 85%) |
| C4 Conflicting memories | pass | success within 3 episodes: `alpha` 100%, `beta` 100%, `sealed` 95.1%; 13,297 conflicts logged, 84 in frozen probes |
| C5 Contextual memory (amended) | pass | without memory 14.7 failed episodes against 7.3 (difference 7.4 [6.2, 8.7]); reuse 96.5%, 96.1%, 95.0% |
| C6 Validity | pass | `blank` 0% on `compose` |
| C7 Integrity | **FAIL** | 321 false stored choice rules for `baby`, all in `sealed` |

**Replay (`results/verify.json`).** 1,605,726 actions in 169,920 tasks replayed with separate physics,
shortest solutions recomputed, probe novelty checked, 2,880 probes reproduced from checkpoints and
all 864 lifetimes reproduced. All of that agreed. Its `passed` field is false only because of the
false stored rules: it counts 1,785 over all four arms (321 `baby`, 321 `ablated`, 330 `conventional`,
813 `blank`). No prerequisite fact was false in any arm. Peak learned memory 1.4 MB. Stage IX and X
tests passed before the freeze.

## Why it failed (read after the run)

`sealed` prerequisites: another target is required when the **sum of two particular attributes** is one
lower **and** its third attribute is a fixed wrap-around offset from the target's. The learner's
comparison language has per-attribute differences, the total over all three, and the number differing.
It has no sum over a chosen pair and no wrap-around difference.

| | `alpha` | `beta` | `sealed` |
|---|---:|---:|---:|
| Seeds where the true prerequisite rule is expressible | 24/24 | 24/24 | **0/24** |
| Seeds ending with no surviving prerequisite hypothesis | 0 | 0 | **24** |
| True prerequisite pairs known at the end | 100% | 100% | 55% (no false alarms) |
| Choice rule accuracy at the end | 100% | 100% | 99.9% |

- **She did not discover the unfamiliar prerequisite structure.** She can only select among forms she
  was built with. When all of them died she kept the individual pairs she had proven and could not
  generalise.
- **She did learn the unfamiliar choice rule**, which was within her feature language.
- **The false rules share the cause.** While hypotheses that were all wrong still survived, they agreed
  that nothing could be blocking, so a blocked attempt was recorded as a wrong choice. The soundness of
  that step depends on the truth being expressible, and nothing checked that.

## Other findings

- The change-detection belief again added nothing: 7.26 failed episodes against 7.18 without it.
- `conventional` matches `baby` on `compose`, `trap` and `unaffected`. Contextual memory matters only
  when worlds alternate.
- Development gave 100% on `alpha` and `beta` and could not warn of this: I wrote both families and
  the learner's language, and they fit each other.
- `sealed` scored lower on `unaffected` tasks before the change (76.0%) than after (86.7%).

## Deviations and limits

- C5 was amended after development, and a reuse defect was fixed after the amended gate first failed in
  development (`AMENDMENT.md`).
- Two harness fallbacks were added before the freeze.
- The sealed family was written by a separate agent that could read `env.py` only. The implementation
  session did not open it until after the final run.
- That session's earlier `check_family` runs were on `alpha` and `beta` only.
- `sealed` and lifetimes 40001-40024 are now **used**. A further attempt needs a new sealed family and
  new seeds.
- One run is what this session issued; files cannot prove no other run happened.

## Corrections after the independent audit

Added 2026-11-28. The text above is unchanged; where it differs from this section, this section is
right. [Full audit](audit/AUDIT.md). The gate outcomes as registered stand: C1, C3 and C7 failed, and
Child is not earned.

1. **The `sealed` C4 pass does not show recovery from a switch.** Most of its successes were on tasks
   the change does not touch. Counting only tasks it does touch: `sealed` 35 of 119 switches (29.4%),
   against 95.7% (`alpha`) and 99.0% (`beta`). `conventional` also passes C4 as registered, and on
   `sealed` touched tasks it did better than `baby` (34.5%).
2. **The `sealed` C2 pass is not evidence of retention.** The same tasks scored 76.0% before the change
   and 86.7% after, so she was still learning. 42% of those probes need no prerequisite.
3. **C5 as registered failed** (`baby` 7.26 failed episodes, `ablated` 7.18). The amended C5 passes
   only because of the reuse fix made after it failed in development: the auditor ran the earlier
   learner on the final lifetimes and reuse was 83.9%, 87.2% and 91.5%, which fails C5c. The fix also
   reverses development change 3, relies on there being only two laws, and the amendment leaves the
   Stage IX belief untested.
4. **Wrong figure in `AMENDMENT.md`:** after the fix, development reuse was 94.4% (`alpha`) and 98.5%
   (`beta`). The 93.1% quoted there was the share of switches where `beta` changed memory.
5. **Omitted effects of the false rules:** in `sealed` stable worlds, where nothing changes, `baby` made
   49 revisions, created 2 spurious memories and logged 125 conflicts. `sealed` training success was
   74.7% over the last 30 stable episodes.
6. **"The choice rule was learned"** holds for law A. Law B's exception in `sealed` can only be
   memorised.
7. **Integrity limits:** `blank` cannot learn inside a probe, so C6 could not fail on `compose` and
   `trap`. Probe novelty is at the level of the needed set only. That the sealed file was not read
   before the run rests on the implementation session's word. Copied rules in new memories were outside
   the false-rule check.
