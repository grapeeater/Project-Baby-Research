# Project Baby findings across Newborn Stages I–III

**Baby stays a newborn.** She learned which readers to trust, when a test was worth buying, and how to choose among six ways of investigating. Choosing her own tests beat a fixed test calendar. Learning which investigation routine to use did not produce a dependable earnings advantage over the strongest simpler planner across fresh worlds.

A “reader” is a sensor Baby can pay to sample before committing to a parcel route or an interpretation of a date. An ordinary job also tells her whether her chosen action worked. Fees, failed jobs and later consequences all count. The three stages asked successively different questions, so their success percentages cannot be read as a growth curve.

| Stage | What Baby demonstrated | What decided advancement |
|---|---|---|
| I · Learning useful knowledge | Solved all 528 feasible held-out parcel starts and all 672 feasible date-parsing starts. | An ordinary cached planner matched her success and fees. A dependable speed advantage was required. |
| II · Choosing when to learn | Completed 13,818 of 17,280 held-out jobs correctly. A periodic tester bought almost as many tests and spent over five times as much on them. | The best adaptive planner completed 13,835 correctly and earned slightly more after fees. |
| III · Learning how to investigate | Used one-, two- and five-job planning horizons. A matched replay showed that some purchases paid off several jobs later. | Earnings finished 0.36 percentage points below the strongest comparator on parcels and 0.03 points above it on date parsing. Both missed the predeclared improvement threshold. |

## Stage I · What transferred to a new task?

Baby started with no evidence about which readers worked or which outputs a caller would accept. Across eight worlds she solved 32 of 256 feasible source starts after 32 exploratory episodes per world, 246 after 128 episodes, and all 256 after 384. On held-out jobs she declined every impossible start and paid the reference minimum observation fee on every successful one.

She then used what she knew about readers and outputs to parse dates without parser training examples. The task supplied the possible cursor and buffer operations and the date conversions. Held-out parcel and parser counts include three passes over the same cases to measure reuse.

When a silent reader began working, her old knowledge solved 160 of 256 feasible starts. After 96 externally scheduled exploratory episodes per world she solved all 256 again and retained the unaffected route on 48 of 48 starts. The external schedule brought her back to a reader she previously had good reason to ignore.

Her planner could share part of a cached decision tree between callers requiring different outputs. This reduced the number of states searched. Average decisions were 5.6% slower than the ordinary cache on parcels and 18.9% faster on the parser. Both uncertainty intervals included gains and losses. The study required evidence of at least a 10% saving in both domains.

## Stage II · When did investigation pay?

Baby estimated a reader’s reliability and the rate at which that reliability might change. Before a job, she compared the posted test price with her estimate of what the information could earn across two jobs. The experiment supplied this two-job calculation. Twelve fresh worlds included stable, sudden, gradual, noisy, recurring and unfamiliar rules.

| Controller | Tests bought | Test fees in simulated credits | Correct jobs out of 17,280 |
|---|---:|---:|---:|
| Self-directed Baby | 2,186 | 33.25 | 13,818 |
| External classroom schedule | 3,888 | 329.15 | 12,960 |
| Periodic tester | 2,160 | 180.43 | 13,727 |
| Best adaptive planner | 2,105 | 32.60 | 13,835 |

Baby bought 1,363 of the 4,236 cheapest tests and declined all 4,500 priced at 15% of the available reward. Against the periodic tester she gained 0.984 percentage points of expected earnings on parcels and 1.260 on date parsing. Relative to the strongest adaptive planner, her differences were −0.066 and −0.047 points. Carrying her learned expectations about change into unfamiliar date parsing yielded +0.009 points, with a 95% interval from −0.117 to +0.142.

She recovered the optimal pattern of choices after all 24 sudden changes, averaging 22.4 jobs, and all 24 gradual changes, averaging 44.0 jobs from the start of the change. She recovered after 61 of 66 evaluable disappear-and-return transitions. She chose the unaffected route on all 1,440 jobs designed to test retention.

On one parcel job, she paid 0.0024 credits to test reader A. It failed. Her reliability estimate fell from 51.3% to 34.8%, she chose reader I, and the delivery succeeded. Across that job and the next seven, the purchase earned 0.6759 credits more than the replay that skipped it. Of 424 sampled purchases, 130 helped, 284 lost money and 10 tied over eight jobs. Larger gains left an average benefit of 0.101 credits per sampled purchase.

## Stage III · Did experience improve her strategy?

Baby selected a routine for eight consecutive jobs. A routine could go straight to work, consider one test over one, two or five jobs, or consider a second reader after a surprising result or a close choice. She updated the value of the routine she used from her actual eight-job earnings after fees. The six routines, decision rules for a second test, and available horizons were supplied. The update learned how to choose among them.

Across 12 new worlds, Baby completed 9,403 of 12,288 held-out jobs correctly and earned 11,094.2039 simulated credits after route and test fees. She skipped tests on 10,880 jobs, bought one on 1,208, and bought two on 200. The 1,608 diagnostics cost 40.6276 credits. She used the five-job horizon on 5,784 jobs.

The primary score was expected earnings after fees as a share of the reward on offer. The strongest conventional comparator in both domains was the Stage II planner with a fixed rate of change. The uncertainty intervals below use paired resampling of the 12 worlds and reselect the strongest comparator within each resample.

| Held-out task | Baby | Strongest planner | Baby’s difference and 95% interval |
|---|---:|---:|---|
| Parcel deliveries | 66.12% | 66.48% | −0.36 points [−1.25, +0.31] |
| Date parsing | 67.18% | 67.16% | +0.03 points [−1.38, +0.80] |

Advancement required the lower end of both intervals to reach +1.00 point. Baby beat a restricted one-job, single-test learner by 1.99 points on parcels and 2.52 on date parsing. This comparison changed both the horizon and access to a second test. The full conventional strategy learner and the uniform routine selector both fell within the uncertainty of Baby’s results. Keeping learned strategy estimates at transfer yielded +0.62 points on early unfamiliar jobs, with an interval from −1.00 to +1.93. Familiar-task retention and the source-plus-deployment expected-earnings check passed.

After unannounced changes, Baby regained the required pattern of good choices after 30 of 36 parcel changes and 34 of 36 stream changes. The fixed-rate planner recovered after 34 and 35 respectively. Individual failures could still mislead Baby. On stable jobs, her downward revisions after a failure increased the average squared error of those reliability estimates from 0.0127 to 0.0395.

### What one test changed

On date-parsing job 40 in world 5651, Baby paid **0.024 credits** to test reader V. Either version would have chosen the same route on that job. Over the next eleven jobs the two versions chose different routes four times. Buying the test left Baby **1.1227 credits ahead** after all fees.

On parcel job 8 in world 5501, testing reader Y increased Baby’s confidence and the delivery succeeded. The version that skipped the test made the same delivery and bought the same test two jobs later. Both earned **6.4846 credits** across twelve jobs.

The evaluator replayed 258 selected paid investigations with and without the purchase. Both copies continued to learn and paid their own later costs. Realized differences across the sample summed to **+9.7414 credits** on the test jobs, **+31.7419** over four jobs and **+38.1945** over twelve. At twelve jobs, 97 helped, 66 wasted fees with the same production routes and downstream choices, 86 changed choices and lost money, and 9 tied. The windows sometimes overlap. Their sum describes the selected comparisons and is separate from the account of actual earnings. The evaluator’s alternate outcomes never entered the deployed learner.

## Resource use and audit

The learned-memory ceiling stayed at 16,000,000 bytes. Peak active learned state was 178,894 bytes in Stage I, 11,433 in Stage II and 54,703 in Stage III. Stage III’s separate conservative bound including serialization and replay workspace was 225,466 bytes. On the local CPU its held-out decision took 0.305 ms at the median and 0.596 ms at the 95th percentile. Learning took 0.036 and 0.080 ms respectively.

Stage I’s finite reference checked 40,248 decisions without disagreement. Its evidence audit reconciled 13,824 scored episodes and 85,032 public action records. Stage II replayed 134,400 jobs and restored 1,092 policy states. Stage III replayed all 165,888 jobs across the eight methods, restored 1,152 checkpoints and independently checked all 774 sampled investigation outcomes across the three horizons. All 70 automated tests passed. Stage I and II evidence was rechecked during Stage III.

**Scope of the verdict.** These experiments establish learning and transfer inside small, typed tasks with supplied actions. The evidence favors allowing Baby to decide when to buy information. It leaves open whether training her investigation strategy adds value beyond a well-designed conventional controller. Baby remains a newborn.

## Finding a specific record on the project computer

The original owner report and scientific assessment for each stage are `OWNER_REPORT.md` and `ASSESSMENT.md` in that stage’s folder. The Stage I folder is the Project-Baby root. Stages II and III use `stage2` and `stage3`. Each has its own `protocol.json`, `results/official/summary.json` and archived raw evidence. The Stage III archive includes `effects.json` for matched replays, `audit.json` for correctness checks and `decision.json` for the advancement criteria. The verified Stage III archive is local Git revision `067d400`.

On the project computer, open **Follow Stage III.cmd**, choose **What the tests changed**, select a replay and press **Inspect the recorded job**. The reader badges, belief updates, fees and earnings shown there come from the saved job record.
