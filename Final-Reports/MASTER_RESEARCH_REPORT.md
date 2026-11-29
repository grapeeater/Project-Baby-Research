# DaveLM research synthesis

**Test whether learning from the difference between two executions improves the next edit or game move. Keep exact, budgeted memory lookup as the second candidate. Retain the ordinary decoder if neither beats its strongest simple control.** None of the reviewed results demonstrates that a randomly initialized 3B model can acquire useful broad coding, gaming and reasoning skills with the available data or training resources.

The intended endpoint is local inference on a Ryzen 7700X, Radeon RX 9060 XT 16 GB, 32 GB RAM and Windows 11. Approximately 3B trainable parameters is a design target, with 5B a preferred ceiling. The first discriminating studies would use much smaller models. This dossier covers public literature and prospective design. The current checkout contains complete reports and bibliographies for all three Sol assignments. An older operational stop record describes an earlier run.

## What the three reviews agree and disagree about

All three require random initialization, observable task outcomes, a credible plain decoder and fixed action or verification budgets. They agree that success on a trace exercise is insufficient evidence of code repair or game planning. Their proposed interventions act on different objects, which changes both the scientific question and the right control.

| Origin | Proposed intervention | Director's judgment |
| --- | --- | --- |
| Sol-01, rejected branch | Preserve the observed reason an attempt failed while discarding its hypothetical state | Use deterministic versioned records in candidate B. A learned writer has to improve on the same verified fields. |
| Sol-01, exact read | Estimate when consulting a past observation improves a verifiable action | Candidate B. Test only after demonstrating reader and timing headroom. Utility-informed routing has close prior art. |
| Sol-02, replay promotion | Use cross-version retrieval utility to decide which experience to rehearse into weights | Defer. First measure whether the sign of a read benefit predicts the sign of an actual update benefit. |
| Sol-02, alternative decision | Replace one action and keep the continuation fixed to localize credit | Optional test in A. Its conclusion depends on the continuation remaining legal and relevant. |
| Sol-03, local branch reuse | Reuse a predicted state delta when the action's relevant inputs match | Defer pending an oracle upper bound. A missed dependency can invalidate an entire search. |
| Sol-03, trace differences | Predict what changes and what persists after an intervention | Core of A. Compare paired versus independent exposure to exactly the same executions. |

Sol-01 favored a recurrent/local-attention challenger early. Sol-02 favored a conventional dense decoder to study retention and feedback. Sol-03 recommended testing explicit and serialized state before custom recurrence. I adopt grouped-query attention for both candidates because it removes a confound. If the recurrent trunk loses a rare identifier, adding lookup might merely repair a weakness introduced by the architecture. Griffin remains a meaningful later challenger with matched context and measured runtime. [Griffin](https://arxiv.org/html/2402.19427) · [Zoology](https://arxiv.org/abs/2312.04927)

Sol-02 and Sol-03 both use a matched pair. Sol-02 asks which action deserves credit for a later outcome. Sol-03 asks which fields differ even when the eventual outcome is the same. Keeping those labels distinct allows pairs with equal final answers, branch rejoining and delayed divergence to teach state reasoning without inventing a winner. The same distinction applies to memory. A past failure can be relevant to the next decision, yet rehearsing it can damage behavior after the rule changes.

## Evidence quality and contrary results

| Evidence available | Weight for this decision | Important limit |
| --- | --- | --- |
| Direct method passages in comparative debugging, interchange intervention training, counterfactual agent replay, selective augmentation and dependency checking | Strong for establishing methodological overlap and designing a control | These methods intervene on different variables, tasks and models. Their success gives little information about the effect size for DaveLM. |
| Direct downstream comparison from Execution Tuning, Table 5 | Strong evidence against equating better execution prediction with better coding in that setting | Pretrained 8B model, different objectives and data. It supplies a counterexample to a broad inference, leaving A's narrower prediction open. |
| Abstract-level results for CodeExecutor, CoDA, adaptive retrieval, MbPA++, MIR and MuZero | Enough to identify established baselines and competing explanations | Insufficient for exact reimplementation, comparative effect sizes or conclusions about random-init joint training. |
| Independent Sol reports and their scoped readings | Broad coverage of recurrence, selection, memory, learning and benchmark design | Repeated citation of the same paper is one observation. Publisher access varied across readers. |
| AMD specification and version matrix, analytical memory counts | Strong for nominal capacity and a documented Windows pairing | No host measurement, kernel validation or throughput estimate for actual use. |
| Proposed common program/game representation, data savings and scale transfer | Hypothesis only | No measured learning curve, data yield, cross-domain transfer or backend timing. |

Armengol-Estapé et al. found improved output prediction with execution training, little coding improvement overall and an input/output prediction trade-off in one fine-tuning comparison. De Masson d’Autume et al. found that random retention could reduce storage substantially with little performance loss in their tasks. Elaborate admission policies must therefore beat simple selection. Zoology reports a much smaller attention model outperforming a larger gated-convolution model on associative recall. Taken together, these results argue for task-specific endpoints and against using model size, trace accuracy or elaborate memory as proxies for useful behavior. [Execution Tuning](https://arxiv.org/html/2503.05703) · [Episodic Memory in Lifelong Language Learning](https://arxiv.org/abs/1906.01076) · [Zoology](https://arxiv.org/abs/2312.04927)

## Connections that change the design

**Debugging and causal learning.** Replacing a variable in a running program exposes which later differences depend on it. Interchange intervention training makes related comparisons inside a neural representation. DaveLM can obtain externally checkable changed and unchanged targets by executing both branches. That is cheaper to interpret than assuming a hidden vector represents a door or binding. It also limits the scientific claim to observable behavior. [Comparative Causality](https://www2.cs.sfu.ca/~wsumner/research/papers/icse2013sumner.pdf) · [Inducing Causal Structure](https://proceedings.mlr.press/v162/geiger22a/geiger22a.pdf)

**Experimental control and planning.** Holding future actions fixed answers a question about one plan. Holding a policy fixed allows the agent to react to a changed world. Those estimates may disagree precisely when planning matters most. Include both and count interventions rejected because the suffix became illegal. [Counterfactual replay for language agents](https://arxiv.org/html/2606.05263)

**Constraint solving and episodic memory.** A logical explanation may rule out future search states. An observed failure in a game or a test run only establishes what happened under particular conditions. B retains its provenance and snapshot. Typed evidence lets a later reader inspect the result and reconsider its applicability. [Generalized NoGoods](https://cdn.aaai.org/AAAI/2005/AAAI05-062.pdf) · [Reflexion](https://proceedings.neurips.cc/paper/2023/file/1b44b878bb782e6954cd888628510e90-Paper-Conference.pdf)

**Build systems and game dynamics.** Both can reuse work when all relevant inputs agree. A build system can record an observed dependency. A learned model can omit an invisible timer or an unoccupied square. An oracle read-set benchmark measures whether there is enough real locality to justify addressing that additional problem. [Build Systems à la Carte](https://www.microsoft.com/en-us/research/wp-content/uploads/2018/03/build-systems-final.pdf) · [CAMPs](https://mitibm.mit.edu/wp-content/uploads/2022/03/CAMPS_Learning-Context-Specific-Abstraction-for-Efficient-Planning-in-Factored-MDPs.pdf)

## Resource and decision boundary

The illustrative reference trunk totals 3.002B trainable parameters. At 16 bits its raw weights occupy about 6 GB. A 4K FP16 cache for one episode adds 420 MiB in the proposed layout. Candidate A's training-only pair head can be dropped in deployment. Candidate B adds payloads, indexing, extra prefill and tail latency on each triggered read. A conventional mixed-precision AdamW example needs about 48 GB at 3B before activations. Full training and useful local inference therefore have very different prospects. A dense 3B × 60B-token illustration costs about 1.08 × 10²¹ FLOPs before generation and evaluation. The necessary token count for the desired skills remains unknown. [Hardware and training assessment](../Scientific-Reviews/FEASIBILITY_ASSESSMENT.md)

The practical ordering would reverse if equally exposed unpaired traces matched A while learned timing beat a tuned lookup rule on held-out tasks at equal cost. It would collapse to the plain decoder if neither advantage survived matched compute, private tests and both domain slices. Even a positive proxy result would authorize a scientific inference only at the tested scale.

## Reading the dossier

- [Architecture proposals](../Proposed-Architectures/ARCHITECTURE_PROPOSALS.md) specify components, causal inputs, label generation and parameter arithmetic.
- [Novelty assessment](../Scientific-Reviews/NOVELTY_ASSESSMENT.md) compares all six hypotheses with their closest precedents. The [source register](../Sources/SOURCE_BIBLIOGRAPHY.md) records who inspected each source and how deeply.
- [Future experiments](../Scientific-Reviews/FUTURE_EXPERIMENTS.md) specify matched controls, endpoints, thresholds and resource caps. The [director verdict](RESEARCH_DIRECTOR_VERDICT.md) ranks candidates and states what evidence would change the decision.
- [Intuition and examples](DAVELM_RESEARCH_LAB_COMPLETE.md#intuition-and-examples) provides worked examples and the scope of the hardware estimates.
