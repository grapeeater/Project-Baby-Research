# Evidence-consistent switchboard learning

[Owner report](OWNER_REPORT.md) · [Advancement decision](results/decision.json) · [Frozen protocol](protocol.json)

Each independent learner starts with an empty observation record. A query is a string of up to four buttons and a light reading. Every button and every reading costs one of the 80 available units. After acquisition, three models are frozen. The evaluator tests predictions on longer strings and asks for one program that controls multiple independently learned boards. All four policies use the same recorded opportunities, physical costs and compute limits. The old Baby, exact conventional learner and suffix learner run from their Stage IV implementations.

The corrected learner filters a shared index of 42,042 canonical machines representing all one-, two- and three-state rules over the observable buttons and binary light. This index explicitly supplies the small-machine prior to Baby as well as to the exact comparator. The corrected learner keeps every indexed rule consistent with the evidence and can switch to larger prefix-based models if the index is exhausted. Fixed search storage is counted once per worker in addition to three blank-to-trained learner instances. The larger fallback is covered by an automated test. The registered experiment measures the two- and three-state families.

A first correction using posterior disagreement per paid action passed the consistency check. In practice, one three-state board still had eight compatible rules when the controller stopped on 99.07% modeled confidence. That board accounted for all 23 wrong practice predictions. Its measured interaction saving on three-state practice boards was 3.61% against the stronger control. The first version and its recorded acquisition are preserved. [Initial candidate](results/dev-consistent) · [Historical evidence reconstruction](results/historical_blockers.json)

The alternative estimates the expected physical cost of future tests using a bounded decision tree, solves the small remaining subproblems exactly, and considers disagreement on a random future button sequence before stopping. On the same practice board it used 50 units and still missed 23 predictions. The remaining rival rules were rare under its prior, despite predicting materially different futures. Both designs had the same worst paired accuracy bound on practice. The registered selection chose the first design, which spent fewer actions. Only that design ran on the final panel. [Lookahead practice](results/dev-adaptive) · [Selection record](selection.json)

The two- and three-state generators use the original Stage IV transition mechanism. For final evaluation, the private sampler rejects laws equivalent to any Stage IV or Stage V practice law and any other law in the same three-board world. Within each family, each new world is sampled independently from the remaining laws. This conditions the benchmark on novelty. The original binary family admits just 60 different observable laws, so cross-world repeats are possible. Policies receive neither the exclusions nor the family. A separate check enumerates every button sequence through length five to verify cross-split separation.

Paired 95% intervals resample entire worlds and reselect the strongest conventional comparator on each draw. Advancement requires the existing lower-bound margin in both families along the same route. Fresh trials may have different timings. Both training and verification use local CPU.

## Final measurements

| Fresh boards | Corrected Baby | Stage IV Baby on the same boards | Exact conventional learner |
|---|---:|---:|---:|
| Two-state long sequences correct | 2,304/2,304 | 2,304/2,304 | 2,304/2,304 |
| Two-state joint goals solved at minimum length | 384/384 | 384/384 | 384/384 |
| Two-state training units per board | 48.67 | 79.06 | 60.67 |
| Three-state long sequences correct | 2,304/2,304 | 2,219/2,304 | 2,304/2,304 |
| Three-state joint goals solved at minimum length | 384/384 | 330/384 | 384/384 |
| Three-state hidden-position pairs distinguished | 48/48 | 40/48 | 48/48 |
| Three-state training units per board | 49.50 | 79.75 | 49.75 |

The preregistered mean of world-paired savings against the stronger conventional comparator was 19.79% on two-state worlds (95% interval 19.13% to 20.35%) and 0.45% on three-state worlds (−0.36% to 1.41%). Both require a lower bound of at least 10% when the performance difference is zero. Baby spent fewer actions on every two-state board, stopping with competing rules still in memory. On the three-state boards she narrowed the committee to one rule on all 48. She matched the conventional learner’s cost on 42 boards, spent less on four and more on two. The three-state test therefore isolates a cost problem on this fresh panel, even though a documented practice failure still limits the safety of more aggressive stopping. [Raw comparisons](results/official/summary.json) · [Practice intervention](results/practice_witness.json)

## Reproduction

From Project-Baby, with Python 3.12, NumPy, and psutil, use new output paths for measurements. A full paper trail includes two development candidates and one formal candidate. The final source commit for a measured replay is recorded in its manifest. This procedure leaves the published evidence in place.

```powershell
py -3.12 -m unittest discover -s stage4 -t . -q
py -3.12 -m unittest discover -s stage5 -t . -q
py -3.12 -m stage5.verify --historical
py -3.12 -m stage5.study --out stage5/results/replay-formal
py -3.12 -m stage5.verify stage5/results/replay-formal
```

Add `--dev --candidate consistent` or `--dev --candidate adaptive` to run a development panel in a separate output directory. The historical workbench and switchboard replay runs against temporary copies. Full earlier-stage regressions are available via the original project modules.

```powershell
py -3.12 -m stage5.preservation --out stage5/results/replay-stage4.json
py -3.12 -c "from stage4.regression import run; print(run()['status'])"
```

The final integrity check combines the stored earlier-stage receipts with the Stage V audit, diagnostic and measured costs. To regenerate a decision for a new formal run, create a new receipts directory, copy the published `historical_blockers.json`, `prior_regression.json` and `stage4_replay.json` into it, then use that directory for both of these commands.

```powershell
py -3.12 -m stage5.diagnosis stage5/results/replay-formal --out stage5/results/replay-receipts/diagnosis.json
py -3.12 -m stage5.certify stage5/results/replay-formal --receipts stage5/results/replay-receipts --out stage5/results/replay-decision.json
```
