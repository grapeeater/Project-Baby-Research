# Feasibility · The cost of a useful decision

The smallest plausible studies are finite planning and program-manipulation tasks on a CPU. An exact finite reference can establish what behavior is possible with the supplied model. It does not establish that an agent can learn that model at acceptable cost. The largest uncertainty for the first architecture is the cost of discovering *when future observations cease to be available*. For the second it is the cost of identifying compatible intentions and searching enough continuations to diagnose a genuinely missing field. These bottlenecks exist even with unlimited space for learned weights.

## What has a finite specification?

| Question | Expiring observations | Learned residual actions |
| --- | --- | --- |
| Can a tiny exact reference be specified? | Yes, with finite states, reports, resources and a bounded horizon. The reference enumerates feasible observable policies including probe effects. | Yes, with finite contexts, intent checks and a bounded residual grammar. An enumerator can label accepted, refuted and unexamined candidates. |
| What must a learner actually discover? | Routable history distinctions, dynamics and probe opportunities, followed by reusable conditional plan fragments. | Guards, fields computable before issue, their update rules and residual scripts preserving *both* intentions. |
| What prevents growth? | Hidden state, lost measurements, expensive resets, exploding belief supports and rare sensor failures. | Ambiguous intent, incompatible operations, large residual grammars, higher-order conflicts and costly identity scoring. |
| What costs remain at inference? | Routing guard checks, belief update, environment measurement, deadline monitoring and fallback search. | Capturing fields on pending actions, matching a valid law, effect checks, invalidation and fallback planning. |
| Scalable special case | Many goals reuse cheap prefixes across sparse, locally changing sensor configurations. | Many commands undergo the same small transformation across contexts and a bounded field captures the difference. |

**Theoretical scope.** If two possible worlds produce identical observations under every admissible policy and require opposite final choices, neither more weights nor a longer search reveals which world is real. A broader grammar can solve a missing-expression problem but increases the cost of establishing that no expression fits. A sensor available only in a reset simulator is privileged training access. A proof using a reference implementation assumes that specification is available to the same comparison arm. [Mathematical bounds](MATHEMATICAL_FOUNDATIONS.md)

## Tiny studies first

A future exact-reference tier might have 8–64 hidden/visible joint states, 2–6 legal action types, 2–4 report values and horizons of 3–8 events. For the second mechanism start with two or three commands, lists or rings of length 3–8, a few binary history predicates and residual scripts of length at most two. These are design points for auditable cases. Even these cross-products are large at their upper ends. Select one small feasible combination at a time. Track training and inference working sets separately. No such case was executed.

At the next tier a learner could have thousands of occupied parameter-like cells, then millions. For example, 1,000,000 four-byte counters occupy 4 MB before keys, arrays, indexes, provenance or free-list overhead. In a proposed small neural control, sweep roughly 10³ to 10⁶ learned scalars with a common typed feature interface. A very small transformer may have insufficient width; tune a recurrent comparator and give the transformer a larger budget tier too. Report solved cases at each budget rather than extrapolating a scaling law. A table row, a script and a neural weight store different information, so parameter-matched comparisons alone can be misleading.

As an explicit illustration, 1,000,000 fixed-size entries of 64 bytes occupy 64 MB. One checkpoint for each of them at 32 KiB would add about 32.8 GB. Sharing a small set of immutable prefixes could greatly reduce that cost when little changes. Wide writes would erase the savings. As another example, a support of 4,096 possible states takes 512 bytes as a bitset, before probabilities and guards. Sending one such support to 100 uncached callers costs 51,200 payload bytes before framing and replies. Short messages require genuinely shared state. Count transmitted bytes separately from final persisted data.

## The requested owner machine

The supplied target is Windows 11, Ryzen 7 7700X, RX 9060 XT with 16 GB VRAM and 32 GB system RAM. AMD lists eight CPU cores and sixteen threads for the 7700X. System RAM and GPU memory are separate pools, with transfer and duplication costs. Use the user-supplied GPU configuration for arithmetic. The product URL selected in the public search returned 404. No backend, driver or execution speed was verified. [AMD CPU specification](https://www.amd.com/en/products/processors/desktops/ryzen/7000-series/amd-ryzen-7-7700x.html)

A plausible local inference placement keeps event queues, small predicate dispatch, policy trees and irregular read/write sets in host memory. A CPU can evaluate the small exact examples without specialized mathematical hardware in principle. If many probes or residual candidates share array layouts, batches of transition masks or feature evaluations could run on the GPU. A single state-dependent match followed by a host decision for every step would repeatedly cross the device boundary. Compute the fraction batchable at a useful latency and measure host/device copies. The ability to store a library says little about whether a turn completes within a game's deadline. Tail time after an invalidation matters more than an average over cache hits.

| Dense reference allocation, decimal GB | 3 billion scalars | 5 billion scalars |
| --- | ---: | ---: |
| Packed 4-bit weight payload | 1.5 | 2.5 |
| 8-bit weight payload | 3 | 5 |
| 16-bit weight payload | 6 | 10 |
| 32-bit weight payload | 12 | 20 |
| Illustrative mixed-precision training at 16 bytes/scalar | 48 | 80 |

The last line assumes two bytes for a weight copy, two for its gradient, four for a master weight and eight for two optimizer moments. Other optimizers and sharding arrangements differ. Quantization adds scale/offset metadata, and can change accuracy. Include model activations, temporary workspace, runtime/OS allocations and sequence caches when applicable. At 3B and 5B, 16-bit weights leave nominal headroom in the supplied 16 GB VRAM. This arithmetic does not establish a runnable backend or tolerable latency with a graph engine in the loop. Conventional full-device training under the table's assumptions exceeds VRAM at both sizes before activations. Local training of a tiny adapter or sparse core is a different regime.

## Local learning versus training elsewhere

Both sparse controllers could update finite tables and clauses locally from structured episodes. An external training system might distribute independent checkpoint families for A and independent bounded script checks for B. Avoid counting near-duplicate branches as independent evidence. On multiple machines, add serialization of checkpoints, barrier waits, conflicting schema revisions, the cost to revalidate returned witnesses and distribution differences between the external simulator and the local interface. Preserve the version of every oracle and tool grammar when transferring a compact library back to the PC. A tiny returned library can conceal expensive external search.

A separately pretrained vision or language adapter might eventually consume most of a ≤5B budget. Its weights, training corpus exposure and privileged supervision must be attributed separately. The proposal first tests learning from scratch. If external training is essential to ground the types, the end-to-end claim becomes conditional on the external data and adapter. Estimated competence at 3B is unknown. No training location, GPU rental, dataset, vendor backend or scaling campaign has been selected.

## A meaningful scale curve

For each architecture report a vector: task success including abstentions, number and cost of real environment actions and resets, p50/p95 decision time, cold-start and post-change latency, peak host and device bytes, durable library bytes, checkpoint bytes, traffic, total work spent learning the library, and reuse before invalidation. Vary horizon, coupling and observation cost separately from memory. One model can have a tiny durable library and an exponentially large transient agenda. A model that only wins after more uses than a rule survives has negative practical value. Compare performance against a conventional planner with the same simulator and a from-scratch transformer at equal information, then compare cost at matched success. The decision about the first proposed trial rests on identifiability and falsifiability. [Future experiments](FUTURE_EXPERIMENTS.md) · [Final verdict](ASTRA_FINAL_VERDICT.md)
