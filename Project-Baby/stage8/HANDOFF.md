# Stage VIII handoff: fix the stopping defect, then test lifetime learning

Written by the auditing session on 2026-11-28 for a separate implementation session.
Work in `C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby`. Python is `py -3.12` (NumPy and psutil are installed).
Local CPU only. No GUI, no viewers, no new dependencies, no paid compute.

## Why this stage exists (audit findings, already measured)

Evidence is in `stage8/audit/` (`oos.py`, `abl.py`, and their outputs). Seeds 700000–700599 are used up; do not reuse them.
Both scripts were written to run from a scratch folder; `abl.py` imports `oos.py`, so run them from inside `stage8/audit/`.

1. **Stage V is not reliable.** On 1,800 fresh three-state boards the frozen Stage V learner
   (`stage5.learner.Learner("consistent")`) made wrong predictions on 81 boards (4.5%). The exact control
   (`stage4.history_learner.HistoryLearner("version")`) failed on 0. Stage V's 48/48 formal result was a roughly 11% lucky draw.
2. **The cause is the stop rule.** `choose_query` stops when the leading rule has at least 99% modelled probability under a
   fixed prior that halves the weight for each extra state. On three-state boards a small machine can look 99% certain while
   hundreds of three-state rules still fit. A typical failure stops at cost 22 with 595 survivors.
3. **Without the stop rule Baby is the control.** Cost 50.24 against 49.98 on three-state boards, with zero errors.
4. **The two-state saving (about 19%, zero errors on 600 boards) is the same bet paying off**, because that family
   matches the hand-supplied prior. The prior was given, not learned.
5. **The old promotion gate is unreachable.** It asks Baby to beat a 100%-accurate control by 3 points, or to save 10% when
   the information bound is 43.4 actions and the control spends about 49. Stage VIII does not use it.

## The idea being tested

One persistent Baby lives through a long stream of boards. She starts with no opinion about rule size and learns the
size prior from her own solved boards. Early in life she should behave like the exact control. With experience she
should earn the early stop where it is safe (two-state lifetimes) and refuse it where it is not (three-state lifetimes).

## What to build

All new code goes in `stage8/`. Do not modify anything in the project root or in `stage2`–`stage7`. Import and reuse:
`stage4.history_world._board`, `stage4.history_world.training_words`, `stage4.history_learner.bank`,
`stage4.history_learner.HistoryLearner`, `stage5.learner.Learner`.

### `stage8/learner.py`

- `SizePrior`: holds pseudo-counts for sizes 1, 2 and 3, all starting at 1.0. `probs()` returns the counts divided by their sum.
  `update(posterior_by_size, discount)` first shrinks the part of each count above 1.0 by `discount`, then adds the
  posterior mass per size (soft counts that sum to 1 per board). It must be picklable and tiny.
- `LifetimeBoardLearner(Learner)`: a per-board learner that takes a `SizePrior` and a `threshold`.
  - Override `_weights()` for indexed survivors: the weight of machine `m` is
    `probs[size(m)] / number_of_machines_of_that_size`. Sizes and counts come from `bank()`.
    Keep the parent's fallback behaviour when `alive` is empty.
  - Stop only when one rule survives, or the leading rule's share of weight is at least `threshold`, or no affordable
    query separates the survivors. Keep the parent's query choice (disagreement per cost).
  - After the board ends, expose `size_posterior()`: the normalised surviving weight per size.
- `Lifetime`: owns one `SizePrior`. `new_board()` returns a `LifetimeBoardLearner` using the current prior.
  `finish(board_learner)` calls `prior.update(...)`. Nothing else carries between boards.

### `stage8/study.py`

Per board: 80-unit budget, menu `training_words(4)`, query cost `len(word) + 1`, exactly as in `stage8/audit/oos.py`
(reuse its `run` loop). After acquisition, score the frozen learner on all 3,159 words of length 5–7. A board is
**failed** if any of those predictions is wrong.

Board stream: board `k` of lifetime `L` is `_board(L * 1000 + k, family_k, 0)`.

Lifetime types, 600 boards each:

- `binary`: all two-state.
- `ternary`: all three-state.
- `mixed`: each board's family is chosen 50/50 by `random.Random(L)`.
- `shift`: boards 0–199 binary, 200–399 ternary, 400–599 binary.

Arms, all run on identical boards:

- `baby`: the lifetime learner.
- `blank`: the same class, but with the prior reset to (1, 1, 1) before every board, so learning is disabled.
- `stage5`: the frozen `Learner("consistent")`.
- `control`: `HistoryLearner("version")`.

Seeds: development lifetimes are `L` = 8001–8003. Formal lifetimes are `L` = 9001–9010. Each `L` runs all four types.

Development may tune only two settings, on development lifetimes only: `threshold` in {0.99, 0.995, 0.999} and
`discount` in {1.0, 0.98}. Pick the cheapest setting with zero failed boards in development. Write the choice to
`stage8/selection.json` and **commit before running formal**. Run formal exactly once.

Output: one JSON-lines file per (type, L, arm) with per-board cost, failed flag, wrong-word count, survivors at stop
and the prior before the board, plus `stage8/results/summary.json`. Use multiprocessing across lifetimes if it helps.
Expected total runtime is around an hour on CPU. Refuse to overwrite an existing results directory.

### `stage8/test_learner.py`

Small unit tests:

- The prior starts uniform and updates as specified.
- With a (1, 1, 1) prior, the learner does not fail on the known failure board `_board(700007, "ternary", 2)`.
- Retained rules never contradict observations.
- Pickling round-trips.

## Infant gate (frozen here, before any Stage VIII run)

Intervals: bootstrap over the 10 formal lifetimes, 10,000 draws, 95%. "Late" means boards 300–599.

| Gate | Requirement |
|---|---|
| G1 Reliability | Failed boards for `baby` across all formal lifetimes and types: at most 0.5%, with the upper 95% Wilson bound at most 1.0%. |
| G2 Not worse than conventional | In every lifetime type, `baby` mean cost is at most 1.02 times `control` mean cost (upper 95% bound of the paired ratio). |
| G3 Learns from experience | `binary` lifetime, late boards: `baby` saves at least 10% against `control` and at least 10% against `blank` (lower 95% bounds). |
| G4 Learning does no harm | `ternary` lifetime: zero failed boards in the late window, and G2 holds. |
| G5 Adapts | `shift` lifetime: G1 holds inside boards 200–399, and mean cost on boards 450–599 is within 5% of the `binary` lifetime's late mean cost. |
| G6 Integrity | Settings committed before formal; formal run once; development and formal seeds disjoint; all four arms on identical boards. |

All six must pass. Report every gate's numbers even if it fails.

## Known risks to watch and report honestly

- **Shift failure.** After about 200 two-state boards the learned prior may be confident enough that the first
  three-state boards get stopped early. This is the most likely way G5 fails. Report failures by position in the shift.
- **Self-confirmation.** Soft counts from early-stopped boards could reinforce a wrong belief. Compare the learned
  prior to the true family frequencies over each lifetime and include that in the report.
- **`blank` may already pass G1 and G2.** If it also matches `baby` on G3, then nothing was learned. Say so.

## Deliverables

1. The code and tests above, with `py -3.12 -m unittest discover -s stage8 -t . -q` passing.
2. `stage8/results/` raw files and `summary.json`.
3. `stage8/REPORT.md` containing:
   - one table of gate results (measured number, threshold, pass or fail);
   - the learning curve as a text table (mean cost per 50-board block, per arm and lifetime type);
   - failures listed by lifetime and board;
   - anything surprising.
4. Do **not** declare a promotion and do not edit earlier stages' reports. State gate results only. The auditing
   session will review the code and numbers before any promotion decision.

Skip viewers, plots, checkpoint/hash/replay machinery and memory metering. None of it is needed for this question.
