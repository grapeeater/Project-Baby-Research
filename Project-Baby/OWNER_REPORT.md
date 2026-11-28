# What Baby learned

Baby learned when it was worth paying to look. She started with no evidence that any reader worked or that any output would satisfy a caller. After 384 exploratory parcel episodes per world, she completed every solvable held-out delivery. She then used the same knowledge on a one-pass date parser without receiving a single parser training example. A conventional planner with ordinary caching achieved the same results. **Keep Baby at the newborn stage.** The experiment earned a reusable testbed and a small planning optimization. It did not earn a larger architecture.

## What changed with experience

| Challenge | Baby's recorded result |
|---|---|
| Before any experience | Abstained on all 288 starts, including 256 solvable cases |
| After 32, 128 and 384 exploratory episodes per world | Solved 32, 246 and 256 of the same 256 solvable source cases |
| Unseen parcel forks | Solved 528 of 528 feasible starts and abstained on all 336 impossible starts |
| Streaming dates with frozen knowledge | Solved 672 of 672 feasible starts and abstained on all 192 impossible starts |
| A previously silent reader came online | Solved 160 of 256 feasible starts using the old knowledge, then 256 of 256 after fresh exploration |

The counts span eight independently seeded worlds. Held-out parcel and parser counts each include three passes over the same cases to measure cache reuse. The reference checked that every successful held-out solution paid the minimum observation fee.

In the parser, Baby could keep a three-byte header before consuming it, continue past another field, and pay to decode the saved header at the end. She had learned which reader badge was informative and which output a reading justified. We supplied the map of possible cursor and buffer operations and the two date conversions. The result demonstrates transfer of reader and decision knowledge to a new task structure. [Replay specific decisions](WALKTHROUGH.md)

The first sign of change was an actual reading from a badge previously recorded as silent. In world 1907 that happened on the fifth action of renewed exploration. Baby withdrew the old prediction. A second reading on action 21 supported its replacement. Across all worlds the unaffected control route continued to succeed on 48 of 48 starts. The experiment supplied the exploratory action schedule. Baby has yet to learn when to go back and test a reader she believes is useless.

## What it cost

Baby used **178,894 bytes** of measured learned memory at peak, including the planner cache, indexes and evidence records. Her Windows process peaked at **25.8 MB**. The 95th-percentile decision took **64 microseconds on parcels** and **67 microseconds on the parser**. Across the eight worlds, initial and post-change exploration cost 12,852 actions and included 1,471 failed episodes. Each competing method received the same experience.

Baby searched fewer possible continuations than the ordinary cache. Her measured average decision was 5.6% slower on parcels and 18.9% faster on the parser. The uncertainty intervals included both a speedup and a slowdown in each domain. Neither met the registered requirement of at least a 10% saving on both. **Further work is justified on how an agent chooses its own tests. This result gives no reason to increase memory or model size.** Residual actions remain a separate research question.

![Measured learning, transfer, adaptation and comparison with ordinary caching](results/official/learning.png)

[Open the viewer](Start%20Baby%20Viewer.cmd) · [Launch and reproduce](README.md) · [Scientific assessment](ASSESSMENT.md) · [Verified raw evidence](results/official/evidence_audit.json)
