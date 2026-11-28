# Scientific novelty under attempted disproof

**Verdict.** Planning with expiring observations is a new combination proposed here whose closest alternative is a cached contingent policy over a learned belief model. The candidate contribution of the residual-action learner is narrower: incompatible sets of successful continuations can trigger the invention of a field captured at issue time and reused by another operation family. Both admit straightforward descriptions in established formalisms. The search supports an experimental distinction, not a priority claim.

## Attack on the observation mechanism

| Claim one might make | Primary disconfirmation or alternative name | What survives |
| --- | --- | --- |
| An agent need only distinguish worlds that require different actions. | Decision region determination explicitly allows overlapping sets of viable decisions. Action-based sensors derive sufficient action information from plans. | Established. A disagreement between two worlds is insufficient if a third action works throughout the live support. |
| A plan can determine its own sensor and the memory it requires. | McFassel and Shell identify plans that defeat a canonical sensor construction, multiple sufficient sensors and limits of reactive plans. | Established problem. “Latest site” requires a specified path and goal. A unique minimal sensor cannot be assumed. |
| An agent can control whether it measures. | Act-Then-Measure separates control and measurement under a particular noiseless observation model and learns with a Dyna-Q variant. | Established. Losing access to a partial measurement and paying for it during transition are meaningful controls. |
| A representation can discard distinctions irrelevant to value. | Value-directed belief compression explicitly relates compressed beliefs to policy quality. Lazy abstraction refines different places to different precisions. | Established. A durable pending measurement contract is a design choice, and might be an incremental compilation improvement. |
| A machine can plan a knowledge-producing action under uncertainty and a deadline. | Belief-space rule synthesis starts from transition and sensor models. Santana studies conditional execution and risk under temporal uncertainty. | Established planning capability. Learn and reuse *where a distinction can be deferred* under independently changing callers and sensors. |

The most damaging alternative is to add a learned sensor-availability bit to a normal belief planner and cache its conditional policy tree with ordinary dependency tracking. That cache can include the first failing branch, goal, deadline and version. The architectures can then have identical observable behavior. To sustain an architectural contribution one must show cheaper discovery, matching or reuse over *fresh* layouts or goals at equal error and memory. A simple win against eager measurement would establish only the value of sensing selectively. [Decision regions](https://proceedings.mlr.press/v33/javdani14.pdf) · [Action-based sensors](https://cse-robotics.engr.tamu.edu/dshell/papers/wafr2020actionsensors.pdf) · [ATM](https://tdsimao.github.io/assets/pdf/Krale2023act.pdf) · [Value-directed compression](https://papers.neurips.cc/paper/2192-value-directed-compression-of-pomdps.pdf) · [Lazy abstraction](https://courses.cs.washington.edu/courses/cse501/15sp/papers/henzinger.pdf)

A related trap comes from LazySP. Several superficially different search policies can evaluate the same sequence of costly edges. If the proposed fragment and a baseline issue the same probes in the same order, reduced wall time can still be valuable, but it is a computational caching result. Separately count distinct interventions and scheduling work. [LazySP](https://personalrobotics.cs.washington.edu/publications/dellin2016lazysp.pdf) · [Belief-space rule synthesis](https://lis.csail.mit.edu/pubs/lpk/kaelbling-rssws13.pdf) · [Bounded-risk execution thesis](https://dspace.mit.edu/entities/publication/ebc229c3-9329-4b1f-938a-ec344bf37687)

## Attack on the residual mechanism

| Claim one might make | Primary disconfirmation or alternative name | What survives |
| --- | --- | --- |
| A change can keep its identity while its representation changes after reordering. | Darcs documents this explicitly, down to the line offsets and type witnesses. | Established. The simple table-sort example illustrates an existing principle. |
| Two changes that agree in one order can always be combined with a third. | Operational transformation separates two-operation convergence and consistency across orders. Some simple insert/delete signatures cannot satisfy both relevant properties. | Reject this claim. A failed triple can indicate missing context or a genuinely incompatible order. |
| A solver can synthesize reordered updates with guarantees. | Randolph et al. apply controller synthesis. Katara synthesizes replicated data structures using a sequential reference and ordering information. | Established. A learned history field must beat generic synthesis with the same grammar, evaluator and access to examples. |
| Contextual independence can cut schedule search. | Constrained dynamic partial-order reduction infers and checks independence under state constraints and explains where local checks may be used. | Established. When the operations already commute unchanged, the proposed learner should have little to add. |
| Repair programs can be learned from examples. | A Microsoft Edge study learns merge resolvers in a domain-specific language. RIM learns refined actions and macros from traces and an incomplete planning model. | Established. Finite residual solution sets as *supervision for durable new fields* are the potentially original trigger. |

The Darcs example even explains why adjacent hunks present difficulties absent in disjoint ones. Giving the proposed learner stable object identities for free could turn a supposed discovery into the selection of a prewritten pointer. A strong control uses those handles whenever they are legitimate and includes capture of a bounded history register whenever the learner may use it. The treatment differs in which incompatibilities it uses to schedule the search for a field. If both choose the same fields as cheaply, the remaining result is an incremental search heuristic. [Darcs commuting](https://darcs.net/Internals/Commuting) · [Darcs context witnesses](https://darcs.net/Internals/Witnesses) · [Operational transformation](https://arxiv.org/abs/1302.3292) · [Conditional independence](https://link.springer.com/chapter/10.1007/978-3-319-96142-2_24)

The strongest positive precedent is also a negative control. With a reliable executable specification and a fixed conflict policy, verified lifting already offers a route to correct replicated operations. With only final edited examples, a merge resolver can fit a tiny fraction of all possible conflicts while scoring well on cases where it responds. The second candidate must report coverage, abstention and intentions lost, alongside accuracy on attempted plans. [Katara report](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2023/EECS-2023-2.pdf) · [Merge resolution study](https://www.microsoft.com/en-us/research/wp-content/uploads/2021/02/icse21_merge_conflict_prose_paper_21_preprint.pdf) · [Refining incomplete planning models](https://ijcai.org/proceedings/2013/360)

## Disposition of the six Sol claims

| Mechanism | Closest operational equivalence | Classification after cross-reading |
| --- | --- | --- |
| Joint grant node | Lift a conflict clause or synthesize a propagator and schedule it at the resource owner. | Combination. Exact projection and a common arbiter are established techniques. Runtime reification needs a gain over equally expressive learned constraints. |
| Predictive region | Refine an interface alphabet and its local assumption automaton, then place the component using a traffic optimizer. | Combination. Sol 03's CoalA precedent directly attacks action-membership discovery. Changing ownership of actual actors is the narrower unresolved claim. |
| Versioned paired credit | Cache difference-reward estimates keyed by a frozen downstream policy and invalidate them on relevant edits. | Incremental credit bookkeeping attached to a possible structural learning loop. Full RollCredits comparison remains open. |
| Recoverable merging | A stochastic automaton learner with bounded replay, discriminating suffixes and undo information. | Incremental memory policy unless it improves reacquisition at equal total bytes. |
| Role substitution | A conditional action model with active tests, provenance and an object-persistence tracker. | Combination. Directional use by consumers may affect cost and calibration. Scoped empirical interchangeability is already familiar. |
| Restoration obligation | Goal regression plus timed subgoals, plan repair and learned compensation macros. | Combination. Evidence-triggered repair of a *learned procedure boundary* remains a plausible variation. |

Neither matching terminology nor failure to find the same noun establishes priority. A purported new mechanism should supply a transition the comparator lacks or a measurable bias in which transition it learns at a given cost. [Sol 01 comparisons](SOL_01_FUNDAMENTAL_ARCHITECTURE.md) · [Sol 02 comparisons](SOL_02_FUNDAMENTAL_LEARNING.md) · [Sol 03 comparisons](SOL_03_FUNDAMENTAL_INTELLIGENCE.md)

## Independent public search record

The director sketched the two mechanisms after reading the three reports and before the 28 queries below. The first 24 were issued in parallel thematic groups, then four targeted queries disambiguated operational transformation, sensor design and patent records. Document opens and within-document searches are additional inspections. A query appearing here records an attempt, regardless of which results were returned.

### Decision-focused measurement

1. `decision region determination overlapping decision regions value information EC2 DRD adaptive tests paper Javdani`
2. `POMDP planning information gathering postpone sensing last responsible moment contingent planning knowledge preconditions lazy sensing`
3. `perceptual aliasing active perception cost of observation Chrisman McCallum Whitehead Ballard Lion algorithm decision state`
4. `active measure reinforcement learning observe before acting action measuring POMDP costly measurement planning reuse policy`

### Compression, timing and diagnostic patents

5. `value directed POMDP compression decision relevant beliefs Poupart Boutilier lossless compression policy`
6. `lazy abstraction Henzinger Jhala Majumdar Sutre local refinement only when needed abstract reachability tree`
7. `contingent planning knowledge level sensing actions postpone sensing lazy contingent planner active diagnosis minimum cost decision tree dissertation`
8. `site:patents.google.com value of information diagnostic test selection sequential tests decision cost actions`

### Patch semantics and transformation synthesis

9. `Darcs theory patches commutation residuals rebase witnesses Darcs patch theory repo documentation commute`
10. `operational transformation TP1 TP2 transformation functions counterexamples synthesis SMT controller convergence paper`
11. `higher dimensional automata residual theory permutation equivalence cube axiom asynchronous transition systems independence tiles`
12. `learning operational transformation functions synthesis commutativity conditions Veracity Servois abstract data types method commutativity synthesis`

### Conditional independence and learned conflict resolution

13. `learning state dependent independence dynamic partial order reduction flanagan godefroid source sets optimal DPOR context sensitive independence conditional commutativity`
14. `program synthesis conflict resolution version space algebra merge conflicts Microsoft PROSE Learn to resolve conflicts programs MergeBERT structured merge`
15. `algebraic theory patches mimic file system learned patch commutation residuals dissertation categorical theory patches Mimram Di Giusto`
16. `site:patents.google.com operational transformation transform operation concurrent edits convergence intention preservation contextual`

### Lazy evaluation, sensing and action models

17. `decision equivalence determination adaptive submodularity decision regions code EC2 Javdani github DIRECT motion planning edge evaluation`
18. `online lazy shortest path planning equivalence class edge evaluation LazySP Dellin Srinivasa dissertation`
19. `active sensing planning under uncertainty conditional plans belief space sensing action can alter state Kaelbling Cassandra Littman`
20. `action model learning conditional effects learn macros compensating operations inverse planning reversible actions regression repair`

### Completion, replicated data and plan reuse

21. `term rewriting critical pairs completion Knuth Bendix decreasing diagrams residual cube property concurrency rewriting thesis`
22. `synthesis of conflict-free replicated data types example driven synthesis reconciliation operations Katara OOPSLA`
23. `operation-based commutative replicated data types semidirect product transforms operations paper Weidner Miller Meiklejohn`
24. `partial order planning plan reuse action permutations parallel independence conditional planning object edits operational transformations learning from examples`

### Targeted patent and mechanism disambiguation

25. `site:patents.google.com/patent/ operational transform collaborative edits transform operation indices document concurrent edits`
26. `site:patents.google.com/patent/ sequential diagnostic tests selecting next test cost Bayesian diagnosis value information`
27. `synthesizing operational transformation functions collaborative editing impossibility TP1 TP2 finite model checking Imine Randolph transformation functions`
28. `automatic synthesis perception sensor information requirements planning action based sensors Erdmann plans stateful sensing minimization sensor design`

## Patents, dissertations, implementations and absences

EP2324400B1 claim 1 includes deriving a Bayesian diagnostic network from a manual, inferring test costs via linear constraints and ranking pending tests. US9063949B2 claim 1 and its description concern reconstructing editing operations using edit costs and transforming the sequence at a remote version. The disclosures give concrete, narrower technical overlap. Neither record establishes the generality, efficacy or legal availability of a research design. Sol's independent records add automata learning, truth maintenance, affordances, compensators and counterfactual credit. [Diagnostic patent](https://patents.google.com/patent/EP2324400B1/en) · [Edit inference patent](https://patents.google.com/patent/US9063949B2/en) · [Campaign source ledger](SOURCE_BIBLIOGRAPHY.md)

Javdani's dissertation and the Santana thesis record cover decision-region tests and temporal conditional execution. Darcs internals and the Katara repository document actual software. The director read documentation and selected paper passages. Repository internals, benchmarks and code behavior were not audited. The independent pass did not identify a directly inspected system that learns cross-family issue-time fields from complete disjoint residual sets, nor one reporting transfer of learned last-observation boundaries against an equally expressive cached contingent planner. These are **unresolved equivalences**. Papers on distributed controller synthesis, active diagnosis, automata register inference, commutativity-condition synthesis and sensor minimization could subsume the remaining claims. Servois and semidirect-product work were searched for but not inspected sufficiently to exclude overlap. Non-English classification searches, patent families, industrial editors and unpublished work were outside coverage. Sol's blocked full texts are recorded in the [bibliography](SOURCE_BIBLIOGRAPHY.md).
