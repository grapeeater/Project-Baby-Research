# Baby chose when to investigate

**Baby should remain a newborn.** She learned which readers to trust, updated how quickly she expected those readers to change, and decided for herself when another observation was worth buying. That improved her results over both externally scheduled approaches. The strongest conventional adaptive planner earned slightly more. The study also failed to establish that carrying her learned expectations into an unfamiliar domain improved her early decisions there.

Across **17,280 held-out jobs** in 12 worlds, Baby chose **2,186 paid tests** and completed **13,818 jobs correctly**. She bought 1,363 of 4,236 tests offered at the cheapest price. She declined all 4,500 tests priced at 15% of the job's reward. She kept receiving evidence from the route she actually used, even on jobs where she skipped the paid test.

| Across the same held-out opportunities | Paid tests | Simulated test fees | Jobs completed correctly |
|---|---:|---:|---:|
| Self-directed Baby | 2,186 | 33.25 | 13,818 |
| External classroom schedule | 3,888 | 329.15 | 12,960 |
| One test every eight jobs | 2,160 | 180.43 | 13,727 |
| Strongest conventional adaptive planner | 2,105 | 32.60 | 13,835 |

The periodic controller bought almost exactly as many tests as Baby. The difference was **which tests she bought and what she paid for them**.

## Watch one decision

[Open the recorded investigation](../Watch%20One%20Investigation.cmd). The viewer opens world 3109 at parcel job 4. Baby estimated that testing reader `a` was worth 0.0535 simulated units. The price was 0.0024. The test failed, lowering her estimated reliability from 51.3% to 34.8%. She used reader `i` and completed the job. Across that job and the next seven, she completed six with the test and five when the verifier replayed the same world without it. The test improved net earnings by 0.6759 units.

She also bought tests she could have skipped. In the same world's recurring-rule condition, job 41, she paid 0.084 to test a reader and received a pass. Omitting that test yielded the same seven completions over eight jobs and saved the entire fee. Across 424 selected paid tests, 130 improved eight-job earnings, 284 reduced them and 10 tied. The larger wins left a positive average. These selected cases are available in the viewer. [Matched replay evidence](results/official/effects.json)

## What did she learn about change?

Baby recovered after all **24 sudden changes** that moved the best route. Recovery took 22.4 jobs on average under the registered behavioral test. When older rules disappeared and returned, she recovered in **61 of 66 evaluable transitions**. Six additional transitions offered too few materially changed choices to score. On all **1,440** test jobs that strongly favored the unaffected reader she kept making the right route choice. In stable environments she still bought 187 tests, including 127 where the already-optimal route stayed selected.

In the new streaming task she received unfamiliar badges and no notice of a rule change. Removing only her learned volatility weights changed 45 paid-test choices over the first 2,304 streaming jobs across branches. The resulting performance difference was **+0.009 percentage points** of normalized net reward. The 95% interval ranged from **−0.117 to +0.142 points**. Her learned expectations affected her choices. Their transfer benefit remains unresolved.

Baby's active learned state peaked at **11,433 bytes**. Her process peaked at **26.3 MB**, and 95% of held-out decisions took **0.345 ms or less**. She has demonstrated cost-sensitive self-investigation in these worlds. The evidence supports keeping the mechanism as a testbed within the existing 16 MB allowance.

[Launch the live viewer](../Start%20Baby%20Viewer.cmd) · [Scientific assessment](ASSESSMENT.md) · [Run and verify](README.md)
