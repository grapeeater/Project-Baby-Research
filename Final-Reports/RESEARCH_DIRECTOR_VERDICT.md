# Research director's verdict

**Rank 1 is the paired-trace decoder. Rank 2 is the decoder with budgeted exact reads. Neither merits a 3B training commitment.** A conventional causal decoder with the same observations, action interfaces and verification budget is the current deployment reference. This ranking orders research questions by the value and cost of resolving them. It does not estimate benchmark performance.

| Criterion | 1 · Paired execution traces | 2 · Budgeted exact reads |
| --- | --- | --- |
| Scientific plausibility | Moderate. Interventions expose which changes persist, but better trace prediction may leave actions unchanged. | Moderate to high for lookup on long episodes. Moderate for improvement from a learned timing rule over a name/version trigger. |
| Originality | Moderate for the observable supervision and cross-domain transfer test as a combination. Low for pairing by itself. | Low for learned utility gating and failure memory. A version-checked exact read under an action budget is a narrow adaptation. |
| Learning efficiency | Uncertain upside. Paired contrasts may expose rare dependencies with fewer unique tasks. Both trajectories and rejected interventions cost work. | Uncertain. May save evidence tokens or repeated attempts. Pairwise gate labels and reader drift consume extra passes. |
| Coding | Targets the consequences of a particular edit. Hidden-test first-attempt repair is more demanding than predicting a return value. | Strong fit for scoped names, old diagnostics and versioned declarations. A deterministic index is a serious rival. |
| Gaming | Direct supervision exists in resettable structured puzzles. Transfer to partial views and long plans is open. | Useful when a clue lies outside the visible history. Limited upside in fully observable games with cheap legal moves. |
| Reasoning | Changed and unchanged fields, delayed divergence and novel compositions give precise tests. | Tests evidence use and calibration on confident mistakes. Correct retrieval alone gives little evidence of planning. |
| Local hardware | Favorable deployment path because training-only heads disappear. GPU compatibility is still unmeasured. | Plausible weight fit. CPU indexing, transfers, extra context and tail latency are additional risks. |
| Training risk | Moderate to high. Pair yield, alignment, correlated labels and lack of useful scratch language are critical. | Moderate to high. Weak readers erase gate headroom, and counterfactual labels become stale. |
| Implementation risk | Moderate. Ordinary decoder operations with considerable complexity in the training data and evaluation. | Moderate to high. Needs isolation across speculative branches, reliable evidence provenance and accounting for read costs. |

I rank A first because the decisive alternative is unusually clean. Give two learners the same two executions and expose the alignment only to one. If the extra relation improves first-attempt decisions at matched total work, there is a reason to retain it even without a new backbone. If it only improves the trace label it trained on, it is a poor foundation for a coding/game generalist. The published downstream coding comparison makes that a credible outcome. [Execution Tuning, Table 5](https://arxiv.org/html/2503.05703)

B may be the better practical answer for repository work if earlier evidence frequently falls outside the context window. Its research case is weaker because outcome-trained retrieval routing and reflection after failure already exist. A baseline that fetches the latest relevant diagnostic by identifier and version may take most of the available gain. To justify B, the gate must choose useful reads that this baseline misses at the same byte, call and latency budgets. [Adaptive-RAG](https://aclanthology.org/2024.naacl-long.389/) · [RECOMP](https://arxiv.org/html/2310.04408)

## What would overturn the ranking?

- **Promote B** if it clears the predeclared two-domain solve-rate and latency gates and A ties the unpaired baseline. Promote it only for coding if the advantage is confined to repositories.
- **Keep A as a specialist** if it helps one domain but a matched cross-domain mix hurts the other. Abandon the shared-reasoning claim if shuffled source-domain motifs confer the same transfer.
- **Select the ordinary decoder** if equally exposed controls absorb both gains or exact symbolic execution is faster and more reliable for the target tasks. Keep any proven deterministic logging or checking utility.
- **Reopen local transition reuse** only if an oracle dependency cache saves significant end-to-end time and learned hits remain reliable under shifted rules. **Reopen replay promotion** only if episodic read benefit predicts improvement following an actual replay update and retrieval-disabled retention improves without slowing new learning.
- **Reconsider the 3B target** if a smaller model reaches the same useful task success with the available data, or local 3B latency misses the application's needs. A 5B ceiling provides no reason to scale up.

## Unresolved before any scale decision

How often can valid matched pairs be obtained without scripting away the hard decisions? Can a scratch learner use natural specifications and exact names before it learns the extra objectives? How often would the right evidence change an already competent decoder's action? Which gains survive removal of privileged state and extra verifier calls? How stable are results across held-out rule families, seed choices and model sizes? How much total data and compute remains after paying for rejected attempts, scoring and tuning?

The searches and parameter arithmetic narrow the design. They provide no direct answer to those empirical questions. The [future experiments](../Scientific-Reviews/FUTURE_EXPERIMENTS.md) give stopping conditions for each proposed mechanism and the [feasibility assessment](../Scientific-Reviews/FEASIBILITY_ASSESSMENT.md) explains why training the reference model would be a separate resource decision.
