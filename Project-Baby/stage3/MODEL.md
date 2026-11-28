# Learning an investigation routine from earnings

Stage II updated beliefs about readers and environmental volatility. Stage III additionally estimates which investigation routine earns the most over eight consecutive jobs. It starts each new study with empty strategy evidence. Low-level dispatch and parsing still use the frozen Stage I binding. Two controls execute Stage II's literal choice and filtering functions. [Stage II mathematics](../stage2/MODEL.md) · [Implementation](policy.py)

## An experiment the learner can actually perform

Every incoming job exposes its available reader badges, each production fee, one common diagnostic fee, the production reward and a noisy public batch hint. Production must choose one route. Before production the agent can test each of up to two distinct badges once. Each paid diagnostic and the chosen production route supply a binary outcome. These observed outcomes update the same finite reliability and volatility filter described in Stage II. Conditions, change points, hidden reliability, alternative outcomes, future orders and replay comparisons stay with the evaluator. Holding public feedback constant, renaming badges preserves the learned strategy predictions. Both strategy learners receive all six public context features described below.

| Routine | Value horizon | Diagnostic actions available |
|---|---:|---|
| Route only | 1 | Commit immediately |
| Single 1 | 1 | Consider one paid test using immediate utility |
| Single 2 | 2 | Consider one paid test using the Stage II two-job value |
| Single 5 | 5 | Consider one paid test using five comparable jobs |
| Cross on surprise | 5 | After a paid test whose observed result had predicted probability below .40, consider the other badge |
| Cross when close | 5 | After a paid test, consider the other badge if the two highest updated immediate net route values differ by less than .24 of the reward |

The agent chooses the target of each permitted test by its predicted economic value and pays only if that value exceeds the listed price. The sequence is greedy at each step. The learner receives the routines, admissible horizons, two guard formulas and diagnostic primitives. What it can learn is when to select a routine, how to value its horizon in an unfamiliar menu, and whether a conditional sequence tends to pay. It does not synthesize arbitrary sequences, learn a new guard formula, or identify a causal diagnostic effect from a single successful job.

## How a horizon changes the calculation

Let \(q_j\) be the latent success probability of badge \(j\). Its conditional distribution given hazard \(h\) has support 0.05, 0.25, 0.50, 0.75 and 0.95. The weights of \(h\in\{.001,.025,.12\}\) and the badge distributions update by Bayes' rule on the outcomes of executed actions. A badge retains its value for the next \(d\) ticks with probability \((1-h)^d\), otherwise the predictive mean of its replacement is one half. Diagnostic and production samples within one job advance this clock once.

For candidate route \(r\) with immediate utility \(U_r=R E[q_r]-c_r\), evaluate

\[
V_H(r)=U_r+\sum_{d=1}^{H-1}\sum_{y\in\{0,1\}}P(Y_r=y)
\max_j \left(R E[q_{j,t+d}\mid Y_r=y]-c_j\right).
\]

The proxy holds today's menu and reward fixed and values the information from today's single production outcome at each future delay. Future production outcomes between today and the proxy job do not update this calculation. At the next real job the agent recomputes its choice. For one-step valuation the sum is empty. At horizon two this is the existing Stage II calculation. At horizon five the posterior information can affect four later decisions, with a different hazard discount at each delay. The finite reference explicitly enumerates the joint hidden grid and observable outcomes at all three horizons.

The predicted value of a prospective diagnostic at badge \(b\) is \(E_z[\max_r V_H(r\mid Z_b=z)]-\max_r V_H(r)\). Hypothetical outcomes used in this formula are transient. They never supply an outcome to a strategy learner or its reliability model. A physical purchase generates the only diagnostic result added to evidence. The two-stage routines start the second calculation using the newly observed first result and updated real posterior.

## Strategy learning and credit

At the beginning of an eight-job block, let \(x\) comprise a constant, the current fee/reward ratio scaled by five and capped at one, mean posterior standard deviation of reliability divided by .45, the gap between the top two immediate net returns in reward units capped at one, a running mean absolute binary prediction error, and the public batch cue encoded as +1 or −1. The error mean begins at .5 and weights the most recent observed outcome by .1. Badge spelling, phase labels and the index of the experiment condition supply no strategy features. Public uncertainty and surprise statistics need not uniquely distinguish noise from drift.

Each routine \(s\) has fixed features for a common intercept, permission to test, \(\log H/\log 5\), the two contingent guards and a .7-scaled indicator of its own identity. Normalize this vector to unit norm, calling it \(a_s\). Baby uses \(a_s\otimes x\) in a single ridge model. One observation can change an untried routine's prediction when their features overlap. The strategy-specific term allows the fitted model to assign distinct values to each complete routine. The conventional disjoint LinUCB control fits a separate ridge model for each full routine using the complete context \(x\). Initial predictive variance for an action at a given context is equal across the two representations.

Initialize the covariance accumulator at the identity and the centered response accumulator at zero. A completed block supplies the target \(y_b=\frac18\sum_t (\mathrm{gross}_t-\mathrm{route~fee}_t-\mathrm{paid~test~fees}_t)/R_t\). Gross reward is the reward actually earned on the chosen route. Only the chosen routine's feature vector \(z\) and its observed target update \(A\leftarrow A+zz^T\) and \(d\leftarrow d+z(y_b-.5)\). The code maintains the corresponding inverse and coefficients by a rank-one update. Predictions are \(.5+z^T A^{-1}d\). This is a regularized expected net return in reward units and can exceed the unit interval.

A routine's selection score is its prediction plus \(.20\sqrt{z^T A^{-1}z}\). With probability .15 the policy samples uniformly from all eligible routines; otherwise it chooses uniformly among tied highest scores. The actual selection probability is recorded before the block. It remains positive for every available routine. The policy may change routines only at block boundaries. It recomputes each individual test's value from current observations and prices. A new routine therefore changes *how* investigation decisions are made across the block. Its training signal includes delayed benefits and all diagnostic costs within that block. Prior investigation, chance outcomes and shifts in the tasks offered can affect that same signal. Benefits after the boundary can be credited to a subsequent routine. There is no off-policy importance estimator or general regret guarantee.

## Controls, transfer and bounded state

The no-context learner uses the same action representation with a constant context. The one-step learner retains the contextual update and can choose route-only or single-1. This jointly removes longer horizons and paired tests. The untrained control chooses uniformly among all six routines and pays the full cost. The frozen Stage II wrappers use their existing decision code with the original volatility mixture or middle fixed hazard. They can update reader beliefs while their strategy stays fixed. The earlier Stage II study identified the middle hazard as its strongest conventional setting. [Stage II assessment](../stage2/ASSESSMENT.md)

The transfer ablation runs the identical Baby source process. Once at entry to each designated held-out branch it resets only the fitted strategy evidence, leaving local laws, volatility belief, RNGs, elapsed jobs and recent prediction errors intact. New badge names receive fresh local reliability rows. Label-independent strategy context and routine coefficients can carry over to the full candidate. Familiar-task retention is measured with disposable copies. The experiment charges their resource costs separately. The production learner cannot consult those rollouts.

State grows to at most 64 observed badges and a fixed number of model entries. With six context features and six full routines, Baby owns a 66-element coefficient array and a 66-by-66 inverse matrix in float64. The disjoint control owns six 6-element coefficient arrays and six 6-by-6 inverse matrices. The raw learner size includes array buffers, Python containers, active block evidence, RNGs, counters, local posterior rows and the inherited low-level binding. Actual measured values are reported with the experiment. The source study fixes the horizon menu and ridge choices before official results. [Protocol](protocol.json)

The candidate draws on computational metareasoning, shared-feature contextual bandits and temporally extended actions. These give strong conventional explanations for both a benefit and a failure. An improvement over a fixed planner alone cannot establish a distinctive learning mechanism. [Callaway et al.](https://arxiv.org/abs/1711.06892) · [Li et al.](https://arxiv.org/abs/1003.0146) · [Sutton, Precup and Singh](https://www.sciencedirect.com/science/article/pii/S0004370299000521)
