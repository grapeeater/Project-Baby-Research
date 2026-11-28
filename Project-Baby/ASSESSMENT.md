# Expiring observations at newborn scale

The registered study passed the finite semantic and empirical learning gates. It failed the comparative advancement gate. The experimentally supported distinction is between two representations of a policy cache. The experiment provides no independent evidence of a new general learning principle.

## Design and information boundary

Eight separately initialized world and exploration seeds permuted the caller meanings, informative badges, fees and packet payloads. The source consisted of six linear parcel templates. The held-out parcel suite used forks and joins, and the parser suite introduced cursor movement with optional retention and overwrite. A separate driver scored the native stream by materializing actual ISO dates. The learner saw a supplied typed map, remaining time, read register, legal actions, reader fees and opaque goal. It learned reader availability and output compatibility from its own executed trial records. The generator's latent bit, reference solver, family labels, seed and hidden goal meanings stayed outside the planner interface. Public route structures can be informative about which site to try. The learned planner obtains each badge law from paid read outcomes. [Environment manifest](ENVIRONMENTS.md) · [Mathematics](SPEC.md)

The shared randomized explorer sometimes paid for uninformative reads and chose wrong outputs. All four methods received byte-identical public discovery records for each world and phase. The initial budget was 384 episodes per world. During training, fixed assessments provided no feedback to the learning methods. Held-out parcel and parser cases each ran three times in shuffled order. Caches were cleared at the start of each held-out domain. What crossed the domain boundary was the fitted model and planning algorithm. Graph-specific cached plans were built afresh. The drift comparison kept the existing cache through adaptation so stale dependencies had to be checked. [Frozen protocol](protocol.json) · [Run manifest](results/official/manifest.json)

The reference enumerated feasible observation-contingent policies and their minimum expected fee under the private laws. It used its own legality, support updates and terminal scoring. Across 13,416 reachable public histories, the three supplied-model planning variants made **40,248 checked decisions** with zero disagreements. The checker exercised all legal actions and 47,232 corresponding native parser transitions, including actions outside the selected policy. Those counts describe exhaustive work within the finite fixtures. A separate audit reconciled **13,824 scored episodes and 85,032 public action records** across 64 workers, rebuilt the discovery hashes, checked checkpoint files and regenerated the primary comparisons. [Qualification](results/official/qualification.json) · [Independent audit](results/official/evidence_audit.json)

## Learning, uncertainty and transfer

| Assessment | Baby on feasible starts | Abstentions on impossible starts | Ordinary cache on feasible starts | GRU plus ordinary planner on feasible starts |
|---|---:|---:|---:|---:|
| Cold source | 0/256 | 32/32 | 0/256 | 0/256 |
| 32 source episodes per world | 32/256 | 32/32 | 32/256 | 161/256 |
| 128 source episodes per world | 246/256 | 32/32 | 246/256 | 246/256 |
| 384 source episodes per world | 256/256 | 32/32 | 256/256 | 256/256 |
| Held-out parcels | 528/528 | 336/336 | 528/528 | 528/528 |
| Held-out parser | 672/672 | 192/192 | 672/672 | 672/672 |
| Changed world before adaptation | 160/256 | 32/32 | 160/256 | 160/256 |
| Changed world after 96 exploratory episodes | 256/256 | 32/32 | 256/256 | 160/256 |

Fresh contingent search matched the symbolic methods on all task outcomes. Every method solved every feasible held-out case at the reference fee after full source training. The GRU made more early commitments. At the 32-episode checkpoint, 38 of its 202 claimed-feasible starts failed. Three other starts succeeded on a sampled payload despite having no policy that could guarantee success on both payloads. A strong-policy reference exposes that difference. After drift the GRU trained on its aggregate of old and new observations and failed to recover the newly feasible starts under its fixed training schedule. An alternative change detector or recency-weighted neural fit would require a separate comparison. [Stage and family results](results/official/summary.json)

In each domain Baby made zero false feasibility claims on impossible starts across the eight worlds. The one-sided 95% upper bound on the frequency of worlds with any such observed violation is 31.2% under an independent-world sampling interpretation. Repeated starts cannot support an episode-level independence assumption. A learned model with two confirming observations remains advisory. Only the supplied, fully specified finite kernel received an exact guarantee.

The local rule change opened a previously blank reader. Baby initially passed up 96 feasible starts and overpaid on 32 successful starts. Further randomized trials supplied contradictory evidence. Across worlds the newly live badge qualified between the 10th and 32nd post-change exploratory actions. The learner recovered the missed starts, returned to the minimum fee on every successful trial, and retained the unaffected route at 48/48. On the route with a newly available cheaper reader, mean fees per start fell from 2.5 to 1.0 at unchanged success. Total fees across all drift cases grew as Baby began completing previously abandoned tasks. [Per-case audit](results/official/evidence_audit.json) · [Trace example](WALKTHROUGH.md)

## What distinguished the caches

The ordinary cache stored complete contingent trees, bound each terminal to an admissible output, shared identical caller contracts, cached unsuccessful searches and tracked dependencies of rejected alternatives. Baby retained the tree with a terminal instruction to bind the caller's currently admissible output. A goal sharing the same need for information could reuse that prefix even when it required the opposite output. The planner's soundness depends on the equal cost of terminal actions and the absence of caller-specific side effects. Both methods had the same effective memory limits and experienced zero evictions on the held-out domains.

| Domain | Expanded states, Baby / ordinary | Cross-caller cache hits, Baby / ordinary | Mean decision, Baby / ordinary | Baby relative time and paired 95% interval |
|---|---:|---:|---:|---:|
| Parcel | 640 / 968 | 672 / 0 | 21.03 / 19.93 µs | +5.6% [−23.3%, +41.1%] |
| Parser | 1,680 / 2,560 | 960 / 0 | 32.77 / 40.41 µs | −18.9% [−51.9%, +52.8%] |

Both caches performed all held-out expansions on the first pass. Later calls still paid for key construction, dependency checks and dispatch. The worst aggregate family timing was the overwrite parser, where Baby took 38.1% longer at equal success and fees. Decision-time samples include Windows scheduling and interpreter variation. The intervals use 10,000 paired resamples of the eight world-level mean decision times. They do not treat the three reuse cycles as independent replication. Total controller work across evaluation decisions and learned-model updates was 0.242 s for Baby and 0.297 s for the ordinary cache. The requirement that the interval support a 10% saving in both domains failed. The reduced number of state expansions and smaller retained cache are evidence of an engineering benefit. A conventional cache using the same deferred binding can express the same optimization. [Registered comparison and uncapped family results](results/official/summary.json)

## Resource and collection costs

| Method | Peak learned bytes | Peak process working set | Peak incremental Python planning allocation in replay | Largest measured per-call transient allocation | Total controller time |
|---|---:|---:|---:|---:|---:|
| Baby | 178,894 | 25.83 MB | 95,904 B | 4,828 B | 0.242 s |
| Ordinary cache | 249,240 | 26.15 MB | 151,464 B | 5,020 B | 0.297 s |
| Fresh search | 18,341 | 25.75 MB | 98,598 B | 11,040 B | 0.620 s |
| GRU plus ordinary planner | 273,379 | 429.64 MB | 144,832 B | 6,656 B | 36.876 s |

Each method received 10,408 exploratory actions during source learning and 2,444 during adaptation. Their respective probe fees were 8,311 and 2,043. The source had 1,218 failed exploratory episodes and adaptation had 253. Learning costs are charged once per method. These four copies of the same evidence are one experimental exposure. The GRU spent 36.65 s in fitting. Recording, environment execution, reference scoring, memory traversal and instrumented replays also took time. For Baby the 16 seeded worker bodies totaled 4.39 s of wall time and 3.09 s of CPU time. Memory audits themselves took 1.55 s. The full orchestration ran for roughly four minutes on a Windows 11 Ryzen 7 7700X, without GPU compute or network services. [Worker measurements](results/official/resources) · [Study status](results/official/status.json)

The 16,000,000-byte ceiling applies to reachable learned structures including their keys, evidence, indexes and policies. Baby's largest saved checkpoint was 12,846 bytes. Its peak learned object graph used 1.12% of the allowance. Windows peak working set covers allocator, native runtime, instrumentation and scorer overhead. The separate allocation replay measured a high-water increment that includes newly retained entries. The per-call transient column is the maximum traced allocation above the larger of a call's start and end allocations. It omits native stack workspace. Peak learned size is sampled at stage boundaries and regularly during interaction, with bounded cache sizes. The raw stream slot used up to three payload bytes. Measurements refer to these implementations and hardware. The fixed 11 development workers, including smoke runs and the full rehearsal, separately consumed 9,245 exploratory actions, 989 failed episodes, 7,504 probe-fee units and 12.06 CPU seconds. Coding, manual inspection and individual unit-test runs have no separate CPU ledger. [Development accounting](results/development-ledger.json)

## Research disposition

Keep the finite benchmark and the guarded terminal-binding implementation. Hold the newborn ceiling. The data support behavioral learning and transfer on a shared typed interface. The study supplied the graph, persistent binary mark, observation grammar, public costs, terminal structure and randomized exploration policy. It did not test self-directed sensor discovery, arbitrary noisy measurements, autonomous schema discovery, goal-language learning, programming, or general game competence. Mixed read outcomes and an unobservable post-read flip were examined as counterexamples at the exact boundary. They were outside the learned benchmark. The six fixed templates per domain and eight seeds limit population inference.

A further small study could test whether the learner can choose when to revisit a previously uninformative sensor under a finite exploration budget. The present adaptation result depended on the shared explorer revisiting it. Keep learned residual actions in reserve under their own reference and comparison protocol. No evidence here warrants combining mechanisms or increasing the developmental budget.
