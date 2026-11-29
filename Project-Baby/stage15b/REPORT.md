# Stage XVb results: knowing what may be missing

Run once from `8533e18` on 2026-11-29: seeds never run before, on previously used worlds, with 240
reachable and 72 unexplained-world lifetimes for each of three learners. **All six Stage XV rows
passed, with the rows unchanged.** No promotion follows. Not audited.

| Row | Requirement | Child | Stage XV | Stage XVb | Result |
|---|---|---|---|---|---|
| S1 | wrong belief at the end, at most 1% of lifetimes | 1 of 240 | 0 | **0** | pass |
| S2 | testable false belief tested by third chance, at least 90% | 99.1% | 99.6% | 99.6% (247) | pass |
| S3 | failed actions per training episode, at most 0.6 | 0.95 | 0.44 | 0.44 | pass |
| S4 | each level (100+ probes) within 10 points | none | two levels out | **all within** | pass |
| S5 | speaks up where proven facts suffice, at least 80% | 0% | 48% | **85%** (all right) | pass |
| S6 | reachable probes at least 95%, no false knowledge | 99.99% | 100% | 100%, none false | pass |

`new` acted exactly as the Stage XV learner on every lifetime; only its statements changed.
16 sampled lifetimes rerun with identical records. Every level used by a probe had practice data.

## Confidence by level

| Level | Probes | Stated | Succeeded |
|---|---:|---:|---:|
| low | 1,390 | 0.7% | 0% |
| partial: proven steps, something may be missing | 698 | 16.8% | 17.2% |
| clear: nothing unchecked resembles a prerequisite (new) | 472 | 95.7% | 89.4% |
| explained | 214 | 93.5% | 100% |
| high | 9,706 | 100% | 99.9% |

## Where it is weaker than the table suggests

- **Middle numbers are not reliable.** Probes where she said 40-60% succeeded 24% of the time (87
  probes, 0.7% of all). The row judges levels, so this does not fail it.
- `clear` is overconfident in two worlds by 3 and 7 points (`g4`, `g5`).
- S4 now has five levels instead of four. Splitting a level can make a row easier; the view by stated
  number above does not depend on the levels, and it shows the middle-range weakness.
- The resemblance patterns and constants were chosen on these seven worlds. **Nothing here shows they
  work on unfamiliar worlds.** The Adolescent examination does that (J4).
- Probes always hold two targets the goal does not need. The learner does not use that count.
- No separate replay with independent physics.

Raw development files are in `dev/`, the final records in `results/final-1.json`.
