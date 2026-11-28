# Learning when to test a reader

Stage II puts a scheduler above a frozen Stage I output skill. Every job exposes two opaque badges, two production fees, a reward for correct completion, and the price of one optional calibration. A calibration is a paid read on a known test object. It does not reveal whether the next production read will be right. An executed production route supplies its own pass/fail observation. The scheduler gets no reliability label, regime, change alarm, payload, simulator seed, unchosen outcome or lookahead into future jobs.

## What is learned

For each badge the learner stores a conditional distribution over reliability values 0.05, 0.25, 0.50, 0.75 and 0.95. Baby also learns how quickly to discount old evidence. She holds three hypotheses about the per-job probability of a new reliability, with hazards 0.001, 0.025 and 0.12. The prior starts uniform over hypotheses and over the five possible reliabilities. Actual test worlds include probabilities between grid points and gradual trends.

After d elapsed jobs, each conditional row moves from P to (1−h)^d P + [1−(1−h)^d] U, where U is the uniform grid prior. A pass multiplies each cell by its reliability; a failure multiplies it by one minus its reliability. Each normalized row remains a local belief. Its evidence likelihood also updates the shared weights on the hazards. A new public badge starts with a fresh reliability row and the volatility experience already accumulated. Two samples in one job advance the clock only once. Surprise changes beliefs through these likelihoods. It does not reveal which hidden rule changed. Shared volatility can affect unrelated predictions, which is why the experiment measures retention on an unchanged reader. Stored conditional evidence has a 64-badge LRU cap.

## Which experiment is worth buying

The production controller compares expected current earnings and the passive information produced by the chosen route. For a possible route j it evaluates today's expected reward minus its fee, plus the expected optimal net return on one subsequent job with the same menu after seeing j's production result. Each future badge can drift once under the current hazard distribution. The future menu is a proxy supplied by the designer. Today's publicly offered menu is its only input. Current and next costs and rewards share the same units.

Let V be this optimal two-job value before a test. For each offered badge b the controller branches on a hypothetical calibration pass or failure, updates its conditional beliefs in workspace, and computes the weighted mean of the new V values. It selects the largest increase in V and buys only if that increase exceeds the actual fee. The production decision then uses the observed result. This distinction matters because buying an observation can duplicate what the selected route would reveal anyway. Simulated observations never enter persistent counts. Tests independently enumerate all 25 two-badge reliability assignments for the finite reference case.

The policy learns its beliefs about reliability and volatility. The value calculation, finite experiment grammar, persistence model and two-job lookahead are engineering priors. Baby does not invent a scientific method or learn how to execute an arbitrary experiment.

## Competing explanations

- Three conventional Bayesian adaptive planners have the same value calculation, action space and posterior-update logic, each with one fixed hazard. The registered domain comparison gives the conventional side the best aggregate result of the three, including reselection in each paired bootstrap sample.
- The external classroom control adapts Stage I's scheduled random exploration to an ongoing stream of jobs. The first 12 jobs in each 32-job block use a uniform production route and an independent 0.48 probability of testing a random badge. The remainder exploit the learned model. The control receives all public feedback and uses Baby's belief learner. Stage I's original offline classroom is separately preserved in its repository history and evidence.
- A stronger scheduled control pays for one randomly chosen badge every eight jobs. It uses Baby's production planner on every job. Independent schedule and dispatch RNGs prevent observations from moving the externally scheduled tests.
- The transfer ablation starts from the identical Baby source experience, tick, RNG, local evidence and learned output skill. Only its shared volatility weights revert to the uniform prior at branch entry. All methods then continue to learn. The reset is an in-memory scientific control confined to an experiment copy.
