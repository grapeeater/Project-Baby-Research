# Mathematical foundations · What an update means

The following finite definitions specify research candidates. Equations marked “criterion” define admission tests or objectives. They confer no convergence or optimality result on a learner with unknown dynamics. Time is measured in environment ticks, work in primitive checks or wall time, storage in bytes. A probability, a byte and a task reward cannot be added without a declared conversion.

## A finite benchmark for planning with expiring observations

Let X contain n hypothesized physical states, including hidden mode and relevant task memory. Let U contain m ordinary actions and probes. Let Y contain k possible reports including silence and explicit failure. A decision occurs after a report. A controlled joint kernel K_u(x',y | x) specifies both state change and observation. Each defined row sums to one. Nominal table size is m × n × n × k. Sparse representation stores only supported outcomes plus a description of unknown mass. An observation action can change x as well as consume time. This avoids assuming that looking is free or passive.

A live belief b is a nonnegative n-vector of total mass one. After action u and observation y, let

```text
w(x') = sum_x b(x) K_u(x',y | x)
p(y)  = sum_x' w(x')
b'(x') = w(x') / p(y)     when p(y) > 0.
```

In the support-only version B' contains every possible successor for that observation. With incomplete evidence, carry the unknown successor where feasible. Observing an event with predicted probability zero interrupts the record and reopens the model. A tiny probability from smoothing supplies a numerical score, never evidence that all physical outcomes were enumerated.

**Identifiability.** In a fully instrumented training stratum, counts N(x,u,x',y) estimate a row and increment only for a completed observation. Hidden x cannot ordinarily be counted. A practical first learner uses observed history classes q and estimates N(q,u,q',y) when both class assignments are routable and stable; after a split, requantify from retained histories or reacquire samples. For ambiguous assignments maintain candidate models/support sets or fit an explicit latent-state model with its cost disclosed. Unlabeled joint traces alone do not identify arbitrary latent kernels. A regime with indistinguishable states and opposite required actions must expose uncertainty or sustain irreducible errors.

### A bounded feasibility recurrence

Let d be a vector of remaining resources (time, probe allowance, scratch bytes), h a remaining action horizon, g the goal including hard path constraints. Augment the state with any finite monitor for those constraints. Define W(B,d,h) for a **fully specified conservative finite model** with known resource upper bounds. At a terminal accepted goal reachable in every member, W is true. At h = 0 with an unmet goal it is false. Otherwise ask whether some u satisfies all of the following:

- u is admissible across B, each possible intermediate effect meets the monitor, and the bounded resources suffice.
- For every possible observable report y, W(Post(B,u,y), d', h−1) holds. The residual d' uses the observed cost or a conservative bound for that branch. If a cost reveals state, include it in y.
- The same u is selected across all indistinguishable members, with subsequent choices a function of the received reports.

This is an AND–OR recurrence for a standard strong bounded policy. Enumeration can also return unknown on running out of compute. An epistemically incomplete model normally yields *unknown physical feasibility* even if a policy solves the sampled model. A probabilistic version can use expected utility and a specified chance constraint, with a cumulative violation budget that travels down branches. Imposing a per-step threshold at every step does not bound whole-episode risk at that same threshold.

For a terminal choice with action sets A_g(x), the common options are the intersection over all x in B. For instance sets {L,R}, {R,F}, {F,L} have nonempty pairwise intersections but empty total intersection. For a nonterminal choice even nonempty total intersection only tests immediate agreement. Consider W following the action with updated support and resources. A policy that secretly chooses a different tail for each unobserved world grants the planner hidden information. This is the reason for branching on y in the recurrence. [Decision region determination](https://proceedings.mlr.press/v33/javdani14.pdf)

### A learned library entry and its cost

A fragment f = (G, P, Z, T, V, E) has an entry predicate G over the live belief/context, a finite common prefix policy P, branch-specific sites Z at which a measurement remains available, tail policies T by outcome, dependency versions V, and evidence E. For a selected plan path, a last usable site is one with a winning measure-and-continue option and no winning further postponement **along the designated suffix under that contract**. Other paths may have different sites. If measurement ceases to matter for g, discharge the requirement. Require a complete successful observable policy tree over G for exact reuse, or tag the entry with its finite validation scope. A changed goal must entail the conditions for the old tree to satisfy the new goal, or require a fresh check.

For empirical retention, a possible criterion is a positive lower bound on matched per-call savings times expected remaining reuse R, exceeding build and amortized upkeep. All terms use the same unit, e.g. milliseconds at fixed success and probe ceilings. R is a forecast; log its errors. Regressions on rare mandatory branches suspend the entry irrespective of its average gain. A failed observation changes transition evidence. A failed estimate of cache savings changes scheduling evidence. Combining them into one counter would confuse accuracy and utility.

With s nonzero transition tuples visited, a sparse filter update costs O(s+n) including normalization in a dense output vector. A support-bitset intersection across n candidate worlds and m actions costs O(n ceil(m/w)) machine words of width w. H steps of tree search can visit O((mk)^H) nodes, excluding the per-node update. Memoization can encounter up to 2^n supports, more with resource budgets; continuous beliefs do not have this finite count. A cache of F entries with total D dependency references and T stored policy nodes costs O(F+D+T) records plus guard and evidence payload. A signature index lookup with r matches still pays for r guards and support coverage checks. Invalidation traverses the reachable reverse edges and can visit D. A distributed call can require a belief bitset of ceil(n/8) bytes, or a short immutable identifier only if peers already have its content. Charge synchronization, multicast fan-out and the serial depth H.

### A timing decision with an explicit price for being wrong

In a hypothetical courier instance an entrance read always costs 2. Waiting costs 1 if the exit reader works and incurs loss 10 if it fails, including failed delivery. Assume zero charge for an unsuccessful read, identical walking costs, no fallback and a known probability p of later availability given the visible lamp. Waiting has expected loss p + 10(1−p). It improves on reading now only for p > 8/9. If p is estimated and its uncertainty interval straddles 8/9, the expected-loss ordering is unresolved. A required guarantee of successful delivery would make the entrance read necessary whenever a failing exit remains possible. A caller whose goal ends before dispatch has a different loss table altogether. Reusing a threshold therefore requires carrying both a sensor-law version and a goal contract. These are stipulated numbers and arithmetic, not sensor measurements.

## A finite benchmark for learning residual actions

Let an issued action i = (signature, arguments, issue-context) have typed transition F_i on its guard domain. An intention predicate I_i(x,trace,z) asks whether the action's original purpose holds on a trace from x to z. Require trace constraints J and an observation map O including downstream effects relevant to the declared goal. The proposal begins with deterministic restorable finite domains where these checks are possible. For action a followed by a candidate residual r of b, define trace t1 = execute(x,[a,r]). Define t2 analogously for [b,s] with s a residual of a. The pair (r,s) belongs to S_x only when

```text
both traces are defined and admissible
I_a(x,t1,end1) and I_b(x,t1,end1) and J(t1)
I_a(x,t2,end2) and I_b(x,t2,end2) and J(t2)
O(t1) = O(t2) under the contract's declared trace projection.
```

The projection can ignore an explicitly unobservable order while retaining intermediate deadlines, costs or identities. Exact endpoint equality in a complete Markov state, including outstanding intentions, supports stronger substitution than equality of sampled projections. Using an empirical pair as a scheduling hint is legitimate under weaker evidence. Search pruning requires coverage of future contexts and compatible costs, not just one matching display or reward. Shared nondeterminism requires either a validated trace relation or explicit comparison of distributions with correct marginals. The initial architecture makes no general stochastic equivalence claim.

Let C be a set of replay contexts with equal visible operands and let D be a finite grammar of **residual templates**, consistently parameterized across all contexts. Use S_x ⊆ D × D. Constant ground scripts in different rooms must first be expressed relative to the same typed inputs. For any cell C_j of a history feature φ, a single uniform pair exists in the grammar iff

```text
intersection_{x in C_j} S_x is nonempty.
```

This is a criterion by definition of a uniform template. Judging that the intersection is empty requires complete search or a sound exclusion in that grammar. Given only lower approximations of S_x, a discovered common element is evidence for tested contexts; an empty intersection is inconclusive. With an unresolved context use three statuses (accepted, refuted, unexamined) for each candidate. A context with S_x empty even after exhaustive checks needs another primitive, another permitted ordering or an incompatibility report.

Candidate φ is itself an executable state machine: z_(t+1) = f_φ(z_t,event_t) with an initialized value and optional missing tag. At issuance, α = read_φ(z_t,operands) travels with the pending operation. For a binary chime switch this needs one initialized mode bit plus a convention for unknown. The feature must read only available events before the binding would be lost. An evaluator's hidden identity is an oracle for the *score*, never an input to φ. Selection minimizes a validation objective such as mean failed intentions + λ times extra field-bytes per issued operation + μ times rule-matching work, with λ and μ in failure-equivalent units. Hard constraints require separate acceptance. Shared capture across multiple action families can amortize cost. A general synthesizer with f_φ in its grammar is an essential equivalence control.

For triple (a,b,c), track the residual intended for c after realizing a and b by each of the two allowed routes. Require that both residuals are admissible and preserve c's issued intention and all previous contracts. Different syntactic scripts can pass. A finite collection of triangles or cubes does not prove global confluence, termination or universal intention preservation. In their specified text-editing setting Randolph et al. show why even signatures that satisfy a two-operation property can lack the information for the corresponding three-operation property. [Randolph et al.](https://arxiv.org/abs/1302.3292)

### Minimal worked incompatibility

Fix a four-position ring numbered 0 through 3. Use a bounded residual grammar containing only mark(1), mark(2) and mark(3) after a turn, and an unchanged turn after an initial mark. Assume the selected piece starts at 2, the turn itself preserves marks, all positions look identical after turning, and the scorer can trace the piece. Under these assumptions the passing *mark* alternatives are as follows.

| Accessible signal before issuance | Turn law in that history | Accepted post-turn mark | Mark-then-turn arm |
| --- | --- | --- | --- |
| Last chime high | 2 moves to 3 | {mark(3)} | mark(2), then turn |
| Last chime low | 2 moves to 1 | {mark(1)} | mark(2), then turn |

The intersection in this bounded grammar is empty. Recording the chime separates these two rows. This explains why trying to learn a better distribution over three unconditional commands cannot guarantee the intended piece. If the grammar includes a direct stable-handle mark, both rows can admit that same template and the trigger disappears. If chimes were never observable, adding a register to the queue would merely carry an unknown value. If a second intervening turn is permitted, the first residual may itself need transformation. A learner that continues to use the original one-click lookup needs a new scope check, even if all its single-turn examples passed.

### Cost, stability and unresolved questions

With p available choices per script step and depth l, the finite grammar may have M = sum from j=0 to l of p^j scripts before typing. Per context, checking all pair combinations costs O(M² V), where V includes both restores, execution and the oracle; independent path checks and endpoint indexing can reduce this when observable signatures factor. Storing accepted pairs explicitly costs up to M² bits per context plus metadata. Evaluating f candidate fields over e labeled contexts naively can cost O(f e M²) bit operations if every cell intersection scans that many bits. With t operation types there are O(t²) pair signatures and O(t³) triples before parameter bindings and guards. Inference can visit every pending action if a single change reorders a long queue. On distributed replicas count the input snapshot bytes per worker, returned candidate/witness bytes and version publication barriers. A short final law can be expensive to discover.

Set strict bounds on live versions, deferred actions and search depth. Promote against fresh contexts after adaptive search. Keep old versions long enough to drain or invalidate pending calls. Replaying one checkpoint repeatedly increases precision about that checkpoint, not the number of independent tasks. For example, after zero errors on N independently sampled representative contexts, the one-sided exact upper error bound at confidence 1−δ is 1−δ^(1/N). This illustration assumes a fixed test, a stable sampling law and no adaptive reuse of the evaluation set. Rare subgroups need their own coverage. Use abstention and count its cost when the grammar or evidence is inadequate.

Open questions include the sample complexity of discovering an affordable observation boundary without a reset, the smallest jointly adequate register under partial observability, and whether useful local revisions remain local after many callers depend on them. None follows from the finite criteria. The [future protocols](FUTURE_EXPERIMENTS.md) separate oracle-model tests from tests of learning the model itself.
