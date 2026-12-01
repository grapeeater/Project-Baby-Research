# Project Baby

**Developmental classification: Child · Stage XVIII-c in development, not registered · Adolescent remains a research target.**

Project Baby is a local, CPU-first research program on learning from interaction. Its agents start with task interfaces and explicit inductive biases, but without the answers to the particular worlds they encounter. They learn from the observable outcomes of priced tests and actions, retain selected evidence across episodes, and are evaluated on whether that experience supports better decisions under change and on unfamiliar tasks. The project is not a pretrained language model, a general-purpose agent, or a single integrated architecture. The developmental labels are project-specific milestones, not comparisons to human cognition.

[Infant promotion](Project-Baby/stage9/PROMOTION.md) · [Toddler promotion](Project-Baby/stage10/PROMOTION.md) · [Stage XI report and corrections](Project-Baby/stage11/REPORT.md#corrections-after-the-independent-audit) · [Stage XI independent audit](Project-Baby/stage11/audit/AUDIT.md) · [Child promotion](Project-Baby/stage14/PROMOTION.md) · [Stage XIV audit](Project-Baby/stage14/audit/AUDIT.md) · [Adolescent recommendations](Project-Baby/stage14/ADOLESCENT_HANDOFF.md)

## Current research status (1 December 2026)

Baby remains **Child**. The owner approved Child after Stage XIV; Stage XIX, the fresh Adolescent examination, has not been run. Stage XVIII and XVIII-b did not pass their registered evaluations. XVIII-b failed P6 with one false established fact in one of 54 lifetimes. Stage XVIII-c is unfinished, uses previously seen worlds, and has not been registered for formal evaluation. Its development results are not promotion evidence.

DeepSeek's [branching learner](Project-Baby/stage18c/learner_branch.py), preserved at tag `stage18c-branch-checkpoint`, keeps disputed laws in separate related memories. Sonnet's subsequent [development record](Project-Baby/stage18c/DEVELOPMENT.md) reports no false established fact on the reused 54-lifetime comparison and improved changed-law retention, but Stage XVI's old-law-return row regressed: 0.764 versus the 0.85 requirement, compared with 0.917 for XVIII-b on the initial three-seeds comparison. A faster-switching variant pooled about 0.83 across usable tuning seeds and also failed; it has not received the full comparison, replay, repeat run, or unit tests. Look-alike worlds show a performance cost and switching-from-birth remains a weakness.

Fable's [latest audit](Project-Baby/stage18c/audit/AUDIT_2.md) proposes that the regression stems largely from missing rules in the memory used for a returning law, because tasks are learned only into the settled memory. This diagnosis is based on one seed per learner and 48 swaps each; its XVIII-b trace stopped on an out-of-memory error. The [current development handoff](Project-Baby/DEVELOPMENT_STATUS.md) gives the proposed next implementation and validation sequence. These are hypotheses and recommendations, not implemented fixes or a registration.

## How Baby is intended to learn

These diagrams show the project's learning goals across its experiments. The sections below describe which pieces have been demonstrated and the limits of those demonstrations.

### From experience to knowledge

```mermaid
flowchart TD
    A[Observe environment] --> B[Retrieve relevant knowledge]
    B --> C[Construct possible explanations]
    C --> D[Select an action]
    D --> E[Observe actual consequences]
    E --> F{Did the prediction match?}
    F -->|Yes| G[Strengthen supporting evidence]
    F -->|No| H[Reconsider explanation]
    H --> C
    G --> I[Retain acquired knowledge]
    I --> A
```

### Context and changing environments

```mermaid
flowchart TD
    A[Current environment] --> B[Evaluate recent experiences]
    B --> C{Has the environment changed?}
    C -->|No| D[Continue using current memory]
    C -->|Yes| E[Examine remembered contexts]
    E --> F{Recognize a previous environment?}
    F -->|Yes| G[Retrieve relevant past knowledge]
    F -->|No| H[Investigate unfamiliar environment]
    H --> I[Develop new contextual memory]
    G --> J[Resume learning]
    I --> J
    D --> J
    J --> B
```

### Combining what she has learned

```mermaid
flowchart TD
    A[Primitive actions] --> B[Observe cause and effect]
    B --> C[Learn relationship A]
    B --> D[Learn relationship B]
    B --> E[Learn relationship C]
    C --> F[Reusable knowledge]
    D --> F
    E --> F
    F --> G[Unfamiliar objective]
    G --> H[Combine relevant relationships]
    H --> I[Construct action sequence]
    I --> J[Execute and verify outcome]
    J --> K[Update knowledge]
```

### Checking a hypothesis

```mermaid
flowchart TD
    A[Retrieve previous knowledge] --> B{Verified in current environment?}
    B -->|Yes| C[Evidence-backed knowledge]
    B -->|No| D[Unverified hypothesis]
    D --> E[Test hypothesis]
    E --> F{Supported by observations?}
    F -->|Yes| C
    F -->|No| G[Reject or revise hypothesis]
    G --> H[Construct alternative explanation]
    H --> E
    C --> I[Use knowledge for decisions]
```

### Developmental roadmap

```mermaid
flowchart TD
    A[Newborn — Basic learning] --> B[Infant — Contextual memory]
    B --> C[Toddler — Skill acquisition and composition]
    C --> D[Child — Unfamiliar rule discovery]
    D --> E[Adolescent — Extended reasoning and planning]
    E --> F[Mature — Broad autonomous learning]
    F -.-> G[Future research — Language acquisition]
    F -.-> H[Future research — External tool use]
    class A,B,C,D completed
    class E current
    class F pending
    class G,H future
    classDef completed fill:#166534,color:#fff,stroke:#22c55e
    classDef current fill:#1d4ed8,color:#fff,stroke:#60a5fa
    classDef pending fill:#374151,color:#fff,stroke:#9ca3af
    classDef future fill:#581c87,color:#fff,stroke:#a855f7
```

Baby is currently a **Child**. The blue Adolescent box is the next proposed research target. Language and external tool use are future questions.

### Current evidence

In small text worlds Baby learns which targets depend on others and which actions advance them. She can use those relationships on short unseen tasks and recognize a returning law within a tested lifetime. Stage XIV's independently audited gates passed and the owner approved Child. The audit also found one reachable lifetime with 96 wrong beliefs, repeated rule forms among the fresh families, slower adaptation after a change and weaker performance in some worlds outside her supplied rule language. Later experiments investigate carrying knowledge across worlds, but neither Stage XVIII nor XVIII-b passed its registered evaluation and XVIII-c remains development work. [Child promotion and limitations](Project-Baby/stage14/PROMOTION.md) · [Independent audit](Project-Baby/stage14/audit/AUDIT.md)

## Research question and foundations

The motivating question is what an agent can learn about **when to obtain information, what to remember, and how to reuse knowledge**, without assuming language-token prediction is its only computational primitive. Each environment supplies a bounded action and observation interface. Its hidden laws are evaluator state, not a source of labels or hints available to the learner unless explicitly declared. The intended progression is from evidence-guided local decisions to learning causal or procedural structure, recognizing when that structure has changed, and combining acquired skills across tasks. Each extension is a hypothesis, not a capability conferred by a milestone name.

The [Phase I synthesis](Final-Reports/MASTER_RESEARCH_REPORT.md) proposed two controlled directions. **Paired execution practice** aligns effects of interventions in two related executions, so a learner can distinguish a causal change from a coincidental pass. For example, an incorrect discount implementation can pass free-shipping cases yet fail when shipping is nonzero. A fair baseline sees the same executions; alignment, collection, and rejected pairs are charged. **Versioned evidence lookup** asks whether requesting a small, exact record improves a decision enough to pay for retrieval. A test from a reverted edit must remain attached to the trial version, not be treated as a property of the current file. Full-context and ordinary keyed retrieval are comparison points. These remain research proposals through Stage XIV. [Comparative debugging](https://www2.cs.sfu.ca/~wsumner/research/papers/icse2013sumner.pdf), [Execution Tuning](https://arxiv.org/abs/2503.05703), and [Adaptive-RAG](https://aclanthology.org/2024.naacl-long.389/) are precedents, not evidence of Baby's performance. The [Phase I feasibility analysis](Scientific-Reviews/FEASIBILITY_ASSESSMENT.md) is a hardware estimate for hypothetical neural models, not a measurement of Baby.

[Phase II](Phase-II/MASTER_RESEARCH_REPORT.md) narrowed the program to two falsifiable proposals:

1. **Expiring observations.** Learn and reuse a policy fragment that preserves the last opportunity to make a required distinction. A one-way courier route can make a color read impossible later even though the move itself is legal. An ordinary contingent planner with an equally expressive cache is the relevant control. Finite belief-space planning and [POMDP planning](https://www.cassandra.org/arc/papers/aij98.pdf) provide the background; [decision-focused sensing](https://proceedings.mlr.press/v33/javdani14.pdf) and [active measuring](https://arxiv.org/abs/2303.08271) explain why paying for information should be judged by improved decisions, not information alone. Stage I implements a narrow finite version; it does not establish a general planner.
2. **Residual actions.** Preserve an intention when another operation changes its operands or frame. If a queued mark on position 2 is overtaken by a clockwise rotation, its residual may be “mark position 3.” A stable object ID can make the transformation unnecessary. In the formal proposal a residual is a continuation that satisfies both original intentions, not just a script yielding an apparently plausible outcome. Distinct successful examples do not prove that no common residual exists. [Mathematical foundations](Phase-II/MATHEMATICAL_FOUNDATIONS.md), [mechanism proposals](Phase-II/ORIGINAL_COMPUTATIONAL_MECHANISMS.md), and prior work on [typed patch witnesses](https://darcs.net/Internals/Witnesses) and [verified synthesis](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2023/EECS-2023-2.pdf) provide the context. A general residual-action learner is not implemented in this release.

The [research verdict](Phase-II/ASTRA_FINAL_VERDICT.md), [deferred and rejected directions](Phase-II/REJECTED_AND_DEFERRED_IDEAS.md), and [bibliography](Phase-II/SOURCE_BIBLIOGRAPHY.md) retain the alternatives. Speculative cache reuse across hidden-state changes, automatic invention of a history field from every conflict, and permanent rehearsal of apparently useful notes were not adopted without a control or tractable test. Larger neural-scale training was not justified by these exploratory results.

## Architecture and learning mechanisms

### Reading the world and selecting an action

Across the studies the common abstraction is a loop: read public observations and task goals; choose a primitive action or stop; receive an outcome; update a stage-specific learner while charging the action budget. Public observations differ by stage. Stage I sees a graph, opaque reader badges, fees, a remaining horizon, and its current reading; it does not see the parcel's hidden bit or the badge and goal laws. Stages X and XI receive structured targets and progress dials, a goal, and whether an action advanced. Stage X's yard represents choosing a tool and using it separately. Stage XI's interface also supplies the fact that law changes do not alter prerequisites. None of these interfaces requires learned vision, language comprehension or autonomous invention of primitive actions.

In [Stage I's finite planner](Project-Baby/brain.py), the public state can be written as $(v,t,m,u)$ for site, remaining ticks, remembered mark and whether the site reader has already been used. The learner uses consecutive confirming observations and invalidates reader versions on contradictions. It computes admissible terminal choices by caller and mark; when the mark is unknown, an action must work in both possible cases, with past unsupported choices excluded. The planner minimizes expected fee then expected action count, subject to feasibility in every modeled branch. If the observation is informative and the binary prior is uniform, a read costs its advertised fee plus the average continuation fee of the two branches. It can abstain if no supported continuation exists. Baby's cache keys on the feasibility of committing under each mark; a leaf binds the actual action to the current caller. The ordinary cache keys on the concrete admissible masks. Both depend on versioned reader laws, including relevant alternatives not chosen. This equivalence is conditional on the finite task assumptions. See the [formal recurrence and controls](Project-Baby/SPEC.md).

### Evidence, experiments, and reusable procedures

[Stages II and III](Project-Baby/PROJECT_BABY_FINDINGS.md) add policies that choose when to buy a diagnostic, then select among a fixed menu of investigation strategies. In one audited Stage II trace, a failed paid test lowered a reader's reliability estimate from 51.3% to 34.8%; the policy selected another reader and succeeded. The avoided-loss estimate comes from the matched replay, not simply from labeling every useful-looking probe a win. Stage III does not invent new tests outside the supplied repertoire.

[Stage IV](Project-Baby/stage4/README.md) stores actual multi-action workbench procedures when it observes a complete sequence of progress, and tests reuse of separately acquired procedures. Its separate switchboard problem asks a learner to infer hidden machine states through paid button/read sequences. [Stage V](Project-Baby/stage5/README.md) maintains a version space: after evidence $e$, retain $H'=\{h\in H:h\text{ predicts }e\}$. The table includes 42,042 canonical machines of one to three states, a supplied prior also given to the exact control. Consistency of every remaining candidate with the evidence does not make the leading candidate true. Stages VI and VII tested whether bounded lookahead or predictive disagreement makes acquiring information cheaper. High modeled confidence and an incomplete probe set both caused premature stopping. The archived failures show why correctness on the recorded Stage V panel is not a guarantee for other boards.

### Context, changed laws, and short-range composition

**Infant (Stage IX).** The [lifetime learner](Project-Baby/stage9/learner.py) maintains hypotheses for when the current run of boards began. Each hypothesis stores soft counts over possible machine sizes. If $p_r(k)$ is the size distribution for run $r$ and $L_e(k)$ the fraction of size-$k$ laws consistent with the board evidence, the update reweights each continuation or restart by $\sum_k p_r(k)L_e(k)$. It then adds the normalized per-size evidence contributions to the counts. The hazard allocates mass to restarts; part of that mass can go to up to four previously learned size distributions. The code caps run hypotheses at 64. It uses the resulting prior to investigate the next board. A memory here is a distribution over rule sizes, not storage of complete past boards or a previous skill library.

**Toddler (Stage X).** The [relationship learner](Project-Baby/stage10/learner.py) stores masks of possible choices keyed by dial step and two markings. It also stores possible prerequisites, expressed as none or all other targets carrying a specified value on one marking axis. A successful action excludes prerequisites that were unmet and fixes its choice in the current context. A failed action can rule out a choice only when the current model says prerequisites are satisfied; it can instead narrow prerequisites if the choice is already known. Otherwise the learner defers the attribution. Generalization intersects compatible masks across observations sharing a marking axis. The planner follows likely prerequisite relations recursively, avoids cycles, and then chooses a legal action by scored choice masks. It composes primitives at decision time; it does **not** save multi-step procedures in this stage.

Stage X updates a trial copy of the current context. On contradiction it tries replaying the current episode against another remembered context. If that fails, it revises the affected rule in a copy and may retain the old context, with a four-context cap. Recency affects context selection or replacement, but the controller takes decisions from one current context, not a posterior mixture of all memories. Retained contexts can make confidently conflicting predictions. The audit found 4,118 such learning decisions; Baby followed the current context each time without explicitly buying evidence or abstaining because of the conflict. The Stage IX learner and the Stage IV procedures are preserved, not integrated into this controller.

**Child attempt (Stage XI).** The [Stage XI code](Project-Baby/stage11/learner.py) uses three target attributes, explicit confirmed versus inherited choice entries, and a shared prerequisite model across contexts. Prerequisite hypotheses are bit masks over ordered pairs of attributes, generated by conjunctions of up to three supplied comparison literals. Direct positive and negative evidence constrain that version space. Success on a target while another is incomplete rules that pair out. If a previously failing choice later succeeds, the difference between the two incomplete sets supplies a disjunction over candidate prerequisites; singleton disjunctions establish direct facts. For a pair not directly determined, a prediction is the sum of surviving weights containing that pair divided by the total surviving weight, with a fallback if the space is empty. The surviving hypotheses are filtered by settled positive and negative evidence, not by a search over arbitrary expressions. Choice scores are computed from compatible feature tables and explicit choice masks; context likelihoods can reweight which memory is active. The original belief ablation did not show a benefit in this study.

A wrong action and a blocked correct action can look identical. In the independently authored sealed family, the true prerequisite compared a **selected pairwise sum** and a **wrap-around offset** together. The prerequisite grammar provides neither of these forms, even though the separate choice model can use some modular features. Wrong surviving hypotheses could all predict that the target was unblocked, causing failed progress to be recorded against the choice. No surviving hypothesis could represent the true sealed relationship on any of 24 seeds. Baby retained some proven pairs but did not invent a new rule form. This is a limit of representation and of how the code attributes evidence, not merely a penalty for a longer action sequence.

### The current Child learner

Stage XIV extends the Stage XII and XIII learner's finite relationship language. It receives visible target attributes, goals, dial progress and action outcomes. It keeps evidence about prerequisite pairs, considers candidate explanations, and uses context-specific choice knowledge to act. During learning it can challenge an unproven prerequisite by trying the target while that prerequisite is open. After a failed action it may follow unproven beliefs again, so a belief is not equivalent to a proven fact. [Learner](Project-Baby/stage14/learner.py) · [Audit](Project-Baby/stage14/audit/AUDIT.md)

The formal study used 948 lifetimes and an independent audit replayed 1,472,419 actions. All nine registered gates passed. The owner-approved Child classification covers the registered small text worlds. The audit found four of eight fresh prerequisite rules repeated earlier rules, and the two genuinely new reachable worlds shared one rule form. On `g7` seed 90012, 96 incorrect beliefs survived in one lifetime. Confidence was withheld on all 1,440 probes in the unreachable families. These findings and the measured adaptation tradeoffs are preserved in the [promotion record](Project-Baby/stage14/PROMOTION.md).

### Comparison with neural approaches

Most Project Baby learners modify explicit counts, bit masks, context tables, or bounded procedure libraries online. These objects can be inspected and linked to interaction traces. The bias that makes those updates tractable also limits what can be learned, as Stage XI demonstrates. A conventional neural network can instead fit distributed features by updating parameters from error signals. A typical generative transformer uses learned representations and attention across tokens, then predicts subsequent tokens; that implementation difference does not make a comparison between all symbolic and neural methods meaningful. [Transformer reference](https://arxiv.org/abs/1706.03762).

Stage I includes a small [GRU prediction control](Project-Baby/recurrent.py) trained on the same paid observations and coupled to the common planner. Later experiments use controls matched to the question at hand: exact finite models, suffix methods, erased memory, one context, or a removed belief mechanism. They are not evaluations of current language models. The repository demonstrates neither frontier-model superiority nor language acquisition, and it claims no new general-purpose architecture.

## Developmental framework

Classification changes require the applicable registered competence and integrity gates to pass and an explicit owner promotion. Published historical protocols remain in force for interpreting their own runs. The later thresholds in the [developmental roadmap](Project-Baby/stage9/SONNET_HANDOFF.md) are proposals until frozen in a specific study.

| Classification | Objective and advancement evidence | Status |
| --- | --- | --- |
| Newborn | Acquire actionable evidence through bounded interaction, distinguish hidden states and explore under resource costs. Stages I–VIII held this classification while the learner improved local investigation, procedure reuse, and switchboard prediction. | Historical starting classification; not a claim that all earlier gates passed. |
| Infant | Demonstrate reliable autonomous investigation over lifetimes, savings where applicable, transfer of learned experience to later boards, and recovery under a registered change test. Stage IX passed all six gates under its approved protocol. | Earned in [Stage IX](Project-Baby/stage9/PROMOTION.md). |
| Toddler | Use learned relations in unfamiliar combinations within budget, adapt to changed contexts, retain unaffected abilities and maintain evidence integrity. Stage X passed T1–T7 under the registered tests and independent recomputation. | Earned in [Stage X](Project-Baby/stage10/PROMOTION.md). |
| Child | Learn prerequisite and choice relationships, solve unseen multi-step tasks and adapt within the registered text-world tests. Stages XI–XIII failed at least one gate; Stage XIV passed H1–H9 and received an independent audit. | **Current**, approved by the owner in [Stage XIV](Project-Baby/stage14/PROMOTION.md). |
| Adolescent | Proposed longer-horizon planning in partially observable tasks, retaining context across interruptions and choosing when to obtain information. Roadmap starting points: ≥85% overall completion, ≥80% by challenge type, and ≥80% recovery on feasible interrupted trials. | Not attempted as a promotion. |
| Mature | Proposed dependable learning in at least four unfamiliar families, combining old and new knowledge while revising mistakes under resource limits. Roadmap starting points: ≥90% overall, ≥80% in each held-out family, with independent replay of all gates. | Not attempted as a promotion. |

Early protocols often required a statistically credible win against a strong conventional baseline to advance. A learner can possess a target skill while a simpler controller does it just as well. The roadmap separates **demonstrated competence** from **architectural advantage**: pass the preregistered behavioral and integrity tests for promotion, and keep controls to show what caused the result and whether the complexity was worthwhile. This does not retroactively promote a failed run, remove comparative gates that were registered for a given stage, or turn parity into a research win.

## Experimental history

| Stage | Study and observed result |
| --- | --- |
| I | [Expiring observations and finite transfer](Project-Baby/STAGE_I.md). Learned reader and caller laws and applied them to new graphs and a typed date-parsing adapter. Sharing feasible prefixes can avoid work, but the finite result is not arbitrary parsing or architectural superiority. |
| II | [Self-directed investigation](Project-Baby/stage2/README.md). Buying diagnostics on demand beat scheduled investigation; a strong conventional adaptive planner earned slightly more. Early unfamiliar-domain benefit and promotion were not established. |
| III | [Learning which investigation strategy to use](Project-Baby/stage3/README.md). A richer menu could help, but learning to choose among six supplied strategies did not deliver a dependable advantage over the strongest simpler controller. |
| IV | [Procedures and hidden state](Project-Baby/stage4/README.md). Observed workbench sequences could be reused in changed combinations. A conventional learner matched the workbench result and obtained the harder switchboard skill more cheaply. |
| V | [Evidence-consistent switchboards](Project-Baby/stage5/README.md). The corrected learner predicted all registered fresh-panel sequences and solved the joint goals at minimum length. Three-state mean paired savings were 0.45% (95% interval −0.36% to 1.41%), below the required 10% lower bound. A preserved practice failure exposed overconfident early stopping. |
| VI | [Sequencing and lookahead](Project-Baby/stage6/README.md). The bounded cost tree saved actions in some cases but made seven three-state prediction errors; three-state savings were 1.98% (95% interval −0.56% to 5.63%). No promotion. |
| VII | [Predictive disagreement](Project-Baby/stage7/README.md). The method lost accuracy and its 0.67% three-state savings interval spanned zero. The 43.40-action bound concerns exact identification under generous assumptions, not goal completion or approximate prediction. |
| VIII | [Lifetime adaptation](Project-Baby/stage8/REPORT.md). Only 4 failures in 24,000 Baby board runs, but just five of six gates passed: G5 recovery failed under the frozen criterion. The work remains a failed Infant attempt. |
| IX | [Infant lifetime study](Project-Baby/stage9/REPORT.md). Six registered gates passed, with 13 failures in 24,000 Baby runs covering 12,000 distinct boards. Later two-state paid actions were 71.2% lower than the exact conventional control and 69.6% lower than the blank arm. The approved one-sided recovery ratio was 0.880; the Stage VIII reference comparison would have failed at 1.070 against its 1.05 limit. The exact control failed no boards, and the novel-context result was limited. |
| X | [Toddler relationship study](Project-Baby/stage10/REPORT.md). All seven gates passed; the [audit](Project-Baby/stage10/audit/AUDIT.md) recomputed results and reproduced 576 lifetimes. The matched one-context implementation could also clear T1–T4. Memory helped most when old rules returned. Of 960 combination probes, 364 were exact training-scene repeats (37.9%); all 596 non-repeats and all 274 probes meeting the stricter new-chain definition succeeded. These are not completely novel mechanisms. The blank arm scored 0% on generalization and unaffected frozen probes under this tight design; during learning, Baby missed the budget 1,003 times in 11,520 episodes. |
| XI | [Child attempt](Project-Baby/stage11/REPORT.md). C1, C3 and C7 failed. 864 lifetimes, 216 checkpoints and a separately written [audit](Project-Baby/stage11/audit/AUDIT.md) expose the gap between the two author-designed families and the independently designed sealed one. Toddler remained the classification at that time. |
| XII | [Unfamiliar composition](Project-Baby/stage12/REPORT.md) failed four gates. A supplied comparison language could not express the critical `s2` relationship; the [independent audit](Project-Baby/stage12/audit/AUDIT.md) found enough evidence was collected but the language could not represent the rule. |
| XIII | [Expanded rule language](Project-Baby/stage13/REPORT.md) passed eight of nine gates. H5 failed when persistent false beliefs impaired familiar tasks. The [independent audit](Project-Baby/stage13/audit/AUDIT.md) also found the defect in a fresh world. |
| XIV | [Belief testing](Project-Baby/stage14/REPORT.md) passed all nine registered gates. A separate [audit](Project-Baby/stage14/audit/AUDIT.md) confirmed the gate results and identified important limits, including repeated rules, one lifetime with 96 wrong beliefs and lower adaptation success. The owner approved [Child](Project-Baby/stage14/PROMOTION.md). |

### Why Stage XI did not establish Child competence

The reported pooled composition result was 77.95% over 2,880 Baby probes, below 85%. Alpha and beta scored 100%; sealed scored 33.5% on composition and 34.2% on look-alike traps. The evaluator logged 321 false written choice rules for Baby in sealed, corresponding to 107 events repeated across three matched conditions. That alone fails integrity, despite agreement in replay. A novel needed set is not a novel collection of component facts: the audit found that most targets and many prerequisite pairs in these probes had previously been needed in training. In sealed, all 223 probes whose needed pairs were already proven succeeded; with an unproven pair only 13.8% succeeded. Stable sealed worlds also produced spurious context revisions. The weakness is not confined to adaptation or to frozen probes.

The audit and [dated report corrections](Project-Baby/stage11/REPORT.md#corrections-after-the-independent-audit) distinguish a registered pass from a strong scientific inference:

- **C2** passed on the registered post-change mean, but sealed rose from 76.0% to 86.7% while still learning. Many probes had no prerequisite; this is not clean retention evidence.
- **C4** passed as written, but counting only switch windows with an affected task gives 35/119 successful sealed switches within three episodes (29.4%), not 95.1%. The single-context comparator reached 34.5% under the stricter analysis.
- **C5** originally compared the change belief with its ablation and failed. The approved [amendment](Project-Baby/stage11/AMENDMENT.md) instead measured contextual memory and reuse; it passed only with a pre-final development fix that relied on the worlds having exactly two laws. The amendment removes the original belief test, and its beta development reuse figure is corrected in the report.
- **C6** passed with an erased, frozen blank arm, which could not learn inside a probe. Zero composition success in that arm is a limited validity check, not proof of the source of Baby's advantage.
- **C7** failed for false written rules; copied rules were outside that check. Independent replay nevertheless agreed on 1,605,726 actions in 169,920 tasks and reproduced all 864 lifetimes. The audit checked the command log for one final invocation, but cannot prove the absence of another invocation or verify the sealed author's isolation beyond documented evidence.

## Limitations and future objectives

- **Integration and rule invention.** The project preserves individual learners and states, not one progressively grown state that uses all of them. A useful next scientific question is whether a common state can preserve and call previously learned mechanisms, and extend the language of relationships when observations rule out the available candidates.
- **Evidence and uncertainty.** A score from a finite grammar is conditional on that grammar. Testing unknown hypotheses, tracking evidence that would distinguish wrong choice from blocking, detecting out-of-model regimes and deciding whether to ask or defer remain limitations. Stored-rule self-consistency alone does not establish truth.
- **Context and autonomy.** Reuse in an alternating two-law world is weaker than discovering a new environment, learning its action semantics, or tracking simultaneous changes. Longer-horizon plans, retained unrelated skills, changing prerequisite structure and truly independent task generators remain objectives.
- **Language and tools.** No language acquisition, live web search, general tool-use policy or learned perception is demonstrated. A controlled interface could separate learning *when* to look up a typed fact from generating a query and reading unstructured results. Open-ended language, safe external interaction and transfer would each need their own evidence.
- **Scale and compute.** CPU results are for small deterministic simulators and bounded memories. Larger action spaces, many competing contexts and richer hypothesis languages can grow search and storage sharply. A sampled peak of about 1.40 MB in Stage XI is learned memory under its accounting rules, not total process RAM or evidence of scalable performance.

## Reproducibility and evidence map

From the repository root, the experiment source is under [Project-Baby](Project-Baby/). Foundations are in [Research](Research/), [Phase-II](Phase-II/), [Proposed-Architectures](Proposed-Architectures/) and [Scientific-Reviews](Scientific-Reviews/). Each stage keeps its own protocol, driver, outcome records and relevant verification code. Start with the archived reports and JSON summaries before running anything. Previously used formal panels and development worlds, including those used in Stages XV–XVIII-c, are consumed evidence, not untouched holdouts for a new advancement attempt.

| Scope | Entry points and records |
| --- | --- |
| I–III | [Stage I setup and reproduction](Project-Baby/STAGE_I.md), [Stage II viewer and reproduction](Project-Baby/stage2/README.md), [Stage III reproduction and audit](Project-Baby/stage3/README.md). |
| IV–VIII | [IV paired workbench and switchboard](Project-Baby/stage4/README.md), [V evidence checks](Project-Baby/stage5/README.md#reproduction), [VI run and audit](Project-Baby/stage6/README.md), [VII run and audit](Project-Baby/stage7/README.md), [VIII protocol amendment](Project-Baby/stage8/AMENDMENT.md) and [formal results](Project-Baby/stage8/results/). |
| IX | [Frozen protocol](Project-Baby/stage9/PROTOCOL.md), [selection](Project-Baby/stage9/selection.json), [raw evidence](Project-Baby/stage9/results/), [aggregate audit script](Project-Baby/stage9/audit/check_results.py), [reconstructed checkpoint and provenance](Project-Baby/stage9/checkpoints/). |
| X | [Protocol](Project-Baby/stage10/PROTOCOL.md), [results and checkpoints](Project-Baby/stage10/results/), [checkpoint SHA-256 manifest](Project-Baby/stage10/checkpoints.sha256), [replay](Project-Baby/stage10/verify.py), [independent audit](Project-Baby/stage10/audit/AUDIT.md). |
| XI | [Protocol](Project-Baby/stage11/PROTOCOL.md), [amendment](Project-Baby/stage11/AMENDMENT.md), [raw evidence and checkpoints](Project-Baby/stage11/results/), [replay](Project-Baby/stage11/verify.py), [independent physics, gate recomputation and rerun scripts](Project-Baby/stage11/audit/). |
| XII | [Protocol](Project-Baby/stage12/PROTOCOL.md), [report](Project-Baby/stage12/REPORT.md), [independent audit](Project-Baby/stage12/audit/AUDIT.md) and [results](Project-Baby/stage12/results/). |
| XIII | [Protocol](Project-Baby/stage13/PROTOCOL.md), [report](Project-Baby/stage13/REPORT.md), [independent audit](Project-Baby/stage13/audit/AUDIT.md) and [results](Project-Baby/stage13/results/). |
| XIV | [Protocol](Project-Baby/stage14/PROTOCOL.md), [report](Project-Baby/stage14/REPORT.md), [independent audit](Project-Baby/stage14/audit/AUDIT.md), [promotion record](Project-Baby/stage14/PROMOTION.md), [checkpoints](Project-Baby/stage14/results/checkpoints/) and [Adolescent handoff](Project-Baby/stage14/ADOLESCENT_HANDOFF.md). |
| XV–XVII | [XV report](Project-Baby/stage15/REPORT.md), [XVI initial result](Project-Baby/stage16/REPORT.md), [XVI retest](Project-Baby/stage16b/REPORT.md), [XVII report](Project-Baby/stage17/REPORT.md), and [independent audit](Project-Baby/stage17/audit/AUDIT.md). |
| XVIII–XVIII-c | [XVIII report](Project-Baby/stage18/REPORT.md), [XVIII-b report](Project-Baby/stage18b/REPORT.md), [XVIII-c development](Project-Baby/stage18c/DEVELOPMENT.md), [first audit](Project-Baby/stage18c/audit/AUDIT.md), and [latest audit](Project-Baby/stage18c/audit/AUDIT_2.md). |

The archived command lines use Windows PowerShell and Python 3.12. A CPU workstation is sufficient for the recorded studies; no GPU, language-model API, or pretrained weights are required. The Stage I formal GRU comparison uses CPU PyTorch and process metering uses psutil; the Stage I interactive viewer uses Tk. Later numerical study drivers use NumPy, with psutil for applicable measurement harnesses. Use the stage's manifest and instructions for version-sensitive runs. Pickle checkpoints are Python-specific and can execute code on load; use only known, trusted files from a verified revision. The Stage IX checkpoint was deterministically reconstructed from a selected shift lifetime and is not an original run-time save.

Run existing unit tests from the experiment directory. The following commands are reproduction instructions, not a new experiment run for this release:

~~~powershell
Set-Location Project-Baby
py -3.12 -m unittest stage9.test_learner stage10.test_stage10 stage11.test_stage11
~~~

To reproduce a formal run, start from a separate checkout at its recorded freeze (IX: **3291d94**, X: **515fcc2**, XI: **57ec89c**) and execute the matching command below from that checkout's Project-Baby directory. Do not delete the published results or execute the formal launchers in the archival checkout: those launchers use fixed output paths and guard against reusing them. Stage IX's formal driver reads the archived selection file when needed; the frozen commit already contains the chosen setting. Run each line only in its matching checkout.

~~~powershell
# IX
py -3.12 -m stage9.study formal
# X
py -3.12 -m stage10.study final
py -3.12 -m stage10.verify
# XI
py -3.12 -m stage11.study final
py -3.12 -m stage11.verify
~~~

For archived verification, use the named audit files in each stage. Keep independent rerun scripts in a disposable copy: some write audit output named like the published receipts. Look for disjoint development and final seeds, matched tasks and budgets across arms, per-lifetime rather than per-action uncertainty estimates, separate replay physics where implemented, and exact limits of novelty and logging. The Stage XI verifier's integrity result is expected to be false because the original artifacts include false stored rules. Reproducing a failed result is not the same as passing it. Stage X and XI audits are archived in full; their separation and what the researchers could independently establish are described in those files.

## Project Baby in Simple Terms

Baby is a computer learner that practices in small simulated worlds. Imagine teaching her to open a gate without telling her which switch works. She tries switches, sees what moved, and keeps notes about what the evidence supports. If a familiar version of the room comes back later, she can sometimes reuse old notes instead of starting over. She can also put a few known steps together to solve a new puzzle.

She is at **Child** after the owner approved advancement based on Stage XIV. She can learn some relationships between targets and use them to solve short, unfamiliar tasks. Her rules still have a limited vocabulary, she can hold wrong beliefs, and she has trouble with some unfamiliar worlds. The next research aims include testing beliefs more reliably, adapting faster and carrying useful knowledge between worlds.
