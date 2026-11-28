# Scientific assessment · learning how to investigate

**Keep Baby at the newborn stage.** Baby learned estimates of what six investigation routines earned, spent money according to their different horizons and guards, and carried her strategy coefficients into new jobs. The experiment did not establish that she selected those routines more effectively than a conventional strategy learner, a strong two-job planner, or uniform random selection from the same repertoire. The clearest gain came against a restricted learner that could neither look past the current job nor buy a second test. Those two changes were ablated together. [Registered protocol](protocol.json) · [Official summary](results/official/summary.json)

## What changed between Stages II and III

Stage II learned reader reliability and volatility while keeping its investigation strategy fixed. Stage III also holds a chosen routine for **eight consecutive jobs**. It fits its prediction only after receiving the block's realized net earnings, including failed jobs and all route and diagnostic fees. The next block can use a different routine. Within a block the agent still reprices tests and revises beliefs after each observation. A routine's candidate horizons are one, two and five comparable jobs. Two routines can consider a different second reader after surprise or a close decision. The experiment supplied this grammar, the horizon choices and the two guards. Acquiring a new experiment primitive or inventing the guard was outside the study.

Twelve fresh worlds each contributed 512 source jobs. Each source state was copied separately into eight 128-job held-out continuations, crossing four conditions with two domains. The stream domain used unfamiliar badge names and physical byte-stream operations. Three additional 64-job runs per world measured retention on familiar tasks. The environment paired menus and potential outcomes across methods. Each method saw only the diagnostics it purchased and the actual result of its chosen route. A separate evaluator had access to alternate outcomes. [World contracts](WORLDS.md) · [Information boundary and evidence audit](results/official/audit.json)

Baby fits a shared contextual ridge model over routine components. The conventional disjoint LinUCB learner receives the same context, selectable routines, horizon values, observations and randomized exploration rule. It fits each complete routine separately. The two Stage II controls execute their original choice algorithms with either a learned volatility mixture or a fixed hazard of 0.025. Additional controls remove strategy context, restrict the temporal repertoire, choose routines uniformly, or erase just the trained strategy estimates at transfer. Shared features and temporally extended actions both have conventional precedents. [Mathematical specification](MODEL.md) · [Research basis](RESEARCH.md)

## Registered primary comparison

The endpoint is expected net reward as a fraction of available production reward. The scorer uses the probability of success of the selected route and subtracts both diagnostic and route fees in reward units. Each point in the table equals one percentage point of the available reward. Estimates are Baby minus the comparator. Brackets give 95% intervals from 10,000 paired resamples of **worlds**. Each resample reselects the strongest of the three full controls. Repeated jobs within a world contribute to its score.

| Comparator | Parcel difference, points [95% interval] | Stream difference, points [95% interval] |
|---|---:|---:|
| Frozen Stage II Baby | +0.37 [−0.17, +0.97] | +0.60 [−0.16, +1.32] |
| Frozen Stage II fixed-hazard planner | −0.36 [−1.25, +0.48] | +0.03 [−1.38, +1.28] |
| Conventional disjoint LinUCB | +0.45 [−0.38, +1.52] | +0.58 [−0.28, +1.54] |
| Strongest of those three | **−0.36 [−1.25, +0.31]** | **+0.03 [−1.38, +0.80]** |
| Context-free strategy learner | +0.41 [−0.54, +1.26] | +0.35 [−0.77, +1.48] |
| One-job, single-test strategy learner | +1.99 [+0.94, +3.16] | +2.52 [+1.65, +3.40] |
| Uniformly randomized routine | +0.36 [−0.48, +1.29] | +0.48 [−0.89, +1.77] |

The strongest-control intervals fell short of the required +1.0-point lower bound in both domains. Both randomized-routine comparisons also missed their required positive lower bounds. Against the strongest point-estimate control, actual success was 1.40 points lower on parcels and 0.21 points higher on streams. Both passed the two-point noninferiority gate. The exact finite tests, no-leakage checks, restoration, earlier-stage regressions and resource gates passed. [Official comparisons and tests](results/official/summary.json) · [Independent verification](results/official/audit.json) · [Regression evidence](results/official/prior_regression.json)

### Where the simpler method worked

| Condition | Baby minus strongest control on parcels | Baby minus strongest control on streams |
|---|---:|---:|
| Stable | +0.31 points vs Stage II Baby | −0.21 vs fixed-hazard |
| Delayed diagnostic value | −0.32 vs fixed-hazard | −0.35 vs fixed-hazard |
| Coupled reader states | −0.81 vs fixed-hazard | +0.09 vs disjoint LinUCB |
| Switching reliability | −1.35 vs fixed-hazard | −0.22 vs fixed-hazard |

These are descriptive condition means without separate uncertainty intervals. The largest parcel deficit occurred under changing rules. On streams, the coupled condition produced the only positive point estimate against its strongest control. In delayed blocks the proxy values future work with today's menu. An initially tolled route can become valuable after the cheap test opportunity expires. The observed deficits are consistent with a limitation of that proxy, although the experiment does not isolate the cause. [Scenario comparisons](results/official/summary.json) · [Environment construction](WORLDS.md)

## Which routines Baby used

Across the 12,288 held-out jobs, Baby used horizon one on 4,872 jobs, horizon two on 1,632, and horizon five on 5,784. Mean chosen horizon rose from 2.95 in the first 32 jobs of each parcel continuation to 3.65 in the final 32. On streams it rose from 3.10 to 3.53. A horizon is a number of modeled opportunities. Only the current job's actions were executed. Of 1,608 diagnostics, 200 were distinct second tests. The close-decision guard produced 166 of those pairs and the surprise guard produced 34. Overall, 139 second tests followed a pass and 61 followed a failure.

Each world contributed 64 actual source-block updates. In world 5501 the first eight jobs earned 0.757 average normalized net reward under cross-on-surprise, moving its selected-context estimate from 0.500 to 0.691. A later block in the stable parcel branch earned 0.574 under the two-job single-test routine and its estimate fell from 0.634 to 0.627. The updates follow the specified learning rule. Chance outcomes, earlier investments, and subsequent changes in offers can influence an eight-job return. Moving a prediction toward its own training target establishes an update, while the held-out controls test its usefulness. [Diagnostic evidence and individual updates](results/official/diagnostics.json) · [Raw traces](results/official/traces/)

### Consequences of paying to look

The offline evaluator selected the first paid diagnostic job in each 32-job group with twelve follow-up jobs available. On copies of trained policies, it removed the selected job's diagnostics, replayed the same potential outcomes, and let both continuations choose and learn normally. There were **258 selected jobs**, including 27 jobs on which Baby bought two tests. The table sums realized simulated earnings attributable to buying the selected diagnostics over that horizon. Each row uses the same 258 starting points.

| Jobs included | Beneficial | Wasteful | Harmful | Tied | Positive gains | Negative losses | Net effect | Mean per selected job |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 51 | 178 | 29 | 0 | +35.1941 | −25.4527 | +9.7414 | +0.0378 |
| 4 | 90 | 91 | 66 | 11 | +68.8952 | −37.1533 | +31.7419 | +0.1230 |
| 12 | 97 | 66 | 86 | 9 | +100.5401 | −62.3456 | +38.1945 | +0.1480 |

A wasteful test lost money while leaving the production route and downstream choices the same. A harmful test lost money and changed choices. The first held-out paid test in world 5501 cost 0.0024 on reader `y`. It lost exactly the fee on the current job. The alternative bought the same reader two jobs later, leaving a tie at both the four- and twelve-job endpoints. Across the selected sample, a minority of tests generated enough value to outweigh the losses over each horizon. This is a conditional result on the sampled investments. The horizons are nested and reveal no outcome for tests the deployed agent never requested. In a two-test job, removing both tests measures their joint effect. No replay outcome entered strategy training. [Matched interventions](results/official/effects.json) · [Independent effect check](results/official/effects_check.json)

## Transfer, retention and noisy changes

On the first 32 jobs of each fresh-name stream continuation, preserving the fitted strategy learner gained **+0.62 points [−1.00, +1.93]** over clearing only its strategy estimates. The transfer gate required a positive lower bound. Both copies retained the identical source reader beliefs, volatility estimates and random-generator state, and both continued to learn. The strategy representation runs on unfamiliar labels. A benefit specifically caused by the transferred coefficients remains unproven.

Revisiting familiar parcel work after the switching branches yielded **+0.75 points [−1.72, +3.13]** after parcel exposure and **+1.17 [−0.54, +2.87]** after stream exposure, each relative to the matched source-only continuation. Both passed the registered −3-point retention margin. These disposable continuations measure retention of the entire functioning policy, including further learning during the revisit. They do not isolate one stored coefficient or skill. [Transfer and retention comparisons](results/official/summary.json)

On switching tasks Baby regained the required pattern of optimal route choices after 30/36 parcel changes and 34/36 stream changes. Including censored cases, mean delay was 14.69 and 12.00 jobs, respectively. The fixed-hazard planner recovered on 34/36 and 35/36, with restricted mean delays of 12.56 and 11.56 jobs. Recovery means choosing the current optimal route on at least four of the last five qualifying menus. Changes were unannounced.

A failure can be ordinary observation noise. In stable worlds Baby revised reliability downward by 0.093 on average across 768 observed failures. The mean squared discrepancy from actual reliability for these selected updates increased from 0.0127 to 0.0395. During the first eight jobs after switching onsets, 238 observed failures drove a mean downward revision of 0.116, while the discrepancy decreased from 0.0968 to 0.0745. These pooled diagnostics describe which direction revisions took under the scorer's known laws. The learner never sees that classification and has no demonstrated detector that reliably separates every noisy failure from a genuine rule change. [Noise and change diagnostics](results/official/diagnostics.json)

## What the experiment cost

| Baby workload | Jobs | Successful jobs | Paid diagnostics | Diagnostic fees | Production route fees | Realized net earnings |
|---|---:|---:|---:|---:|---:|---:|
| Source learning | 6,144 | 4,493 | 795 | 21.3698 | 829.8960 | 5,478.1342 |
| Held-out deployment | 12,288 | 9,403 | 1,608 | 40.6276 | 1,680.2685 | 11,094.2039 |
| Retention runs on copies | 2,304 | 1,705 | 273 | 7.6150 | 279.7780 | 1,992.8070 |

Baby's source-plus-deployment expected normalized earnings were 12,087.765 across 18,432 jobs, above the strongest control's 12,060.927. This passed the full-cost economic gate. The fixed-hazard control earned more actual simulated money, 16,623.7717 versus Baby's 16,572.3381. The distinction follows from sampled success and varying job rewards. The registered deployment claim uses the paired world comparison in each domain, which failed. [Complete source and deployment accounts](results/official/summary.json)

Baby used **54,703 bytes** of active learned state at peak. Counting live state, checkpoint serialization and the separately measured workspace conservatively raised this to 225,466 bytes, within the 16,000,000-byte ceiling. The incremental allocation replay peaked at 121,822 bytes. The highest Baby worker working set was 36.07 MB. Held-out decision latency was 0.305 ms at the median and 0.596 ms at the 95th percentile. Learning latency was 0.036 ms and 0.080 ms at those percentiles. Across its source, deployment and retention branches Baby used 6.14 s of measured decision time and 0.86 s of measured learning time. Its worker bodies consumed 14.95 CPU seconds, including simulation, tracing and instrumentation. Source and branch checkpoints occupied 7.02 MB cumulatively on disk.

All 96 formal workers completed in 261.38 s of elapsed orchestration time and used 106.08 aggregate worker CPU seconds. The separate intervention analysis executed 21,528 factual or alternative jobs, including 3,096 counterfactual jobs. The independent intervention check executed another 24,366 and verified all 774 horizon outcomes. These checks consumed computation after data collection. The independent public-only audit took 83.23 s elapsed and 73.16 CPU seconds. It replayed all 165,888 jobs, reconciled 17,736 diagnostics and 20,736 complete blocks, restored 1,152 checkpoints, and recomputed the paired intervals and gates. [Measurements](results/official/resources/) · [Completed run](results/official/status.json) · [Audit](results/official/audit.json)

The evidence supports a working on-policy investigation-strategy learner in this finite menu and a measured value for a richer repertoire over a restricted one. It does not support infant-stage promotion, a general ability to invent experiments, or superiority over conventional contextual learning. The fixed tests, eight-job credit window, two-reader model, coupled hidden changes, shared typed adapter and twelve-world sample bound the conclusion.

