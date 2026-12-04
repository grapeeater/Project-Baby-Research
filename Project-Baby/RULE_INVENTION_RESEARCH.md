> **Provenance (added 2026-12-04, report text below unchanged).** Written 2026-12-02 in the OpenCode worktree `glowing-pixel` (detached at `e7224ad`) and moved into the project when that worktree was removed at the owner's direction. The `Project-Baby/...` file references are relative to the repository root.

# Project Baby — Can Baby Expand Her Own Rule Language?

**Research and planning report. No implementation changes. No formal examination worlds. No experiments launched.**

Date: 2 December 2026  
Scope: Stage XI failure, its audit, subsequent architecture, and a bounded proposal for failure-grounded predicate invention.  
Status: exploratory research only. Baby remains **Child**. Stage XVIII-c remains unfinished and unregistered. This report does not propose a promotion, a protocol change, or a fix for the current Stage XVIII-c regression.  
File references below are relative to `Project-Baby`; this report is a standalone artifact in the session workspace and is not part of that checkout.

> **Non-interference note.** Another session is reproducing Stage XVIII-c. I read the committed source, reports, audits, and raw records; I did not modify the Project-Baby checkout, stop processes, run learner lifetimes, generate worlds, or use paid services. The only execution was a small static import of existing modules to measure the fixed tables and check whether the Stage XI `sealed` rule is expressible in the current grammar (Appendix A).

---

## 0. Bottom line

**Answer in one sentence:** Baby could eventually expand her rule vocabulary in a bounded, testable sense—learning a new predicate definition from her own facts within a supplied meta-grammar—but she could not invent a new primitive, a multi-object relation, or an open-ended language without a substantial redesign.

1. **The specific Stage XI limitation is fixed.** The `sealed` prerequisite required a sum over a chosen pair of attributes plus a wrap-around offset. The current Stage XII tier-1 language contains both forms. I verified that the exact rule is expressible as a two-literal conjunction on **24 of 24** committed `sealed` seeds (Appendix A). The claim that "the Stage XI sealed rule is still outside Baby's language" is false for the current architecture.
2. **The general limitation remains.** Baby still selects from a finite, programmer-supplied language. She cannot construct a new derived quantity, a new relation over more than two targets, or a new rule-combination operator. The documented failures have moved to worlds such as `g4`, `g5`, and `g6` (unreachable under the project's registered ≤2-condition criterion), to hard lock shapes, and to complex choice-rule exceptions. The current tier 3 may express more than that criterion; whether it does is an open diagnostic question, not a settled result. Stage XII states the point directly: *"She combines building blocks. She does not create a missing one."*
3. **The specific Stage XI attribution failure is also fixed, by a different change.** Stage XI wrote 321 false choice rules because a blocked action was attributed to a wrong choice while all surviving hypotheses were wrong. Stage XII made only action-proven facts count and kept explanations strictly between 0 and 1; later audits report zero false stored facts in unreachable worlds. The remaining one-false-fact failure in Stage XVIII-b came from memory mixing, not from representation, and is a different defect.
4. **A bounded experiment is feasible without a core redesign — at representation level 2, not level 3.** A per-learner overlay that proposes one new binary predicate, defined by a short expression over existing observable atoms plus a small set of generic derived atoms, can be added at the `Relations` boundary. It does not require changing the environment, the 4,096-pair representation, or the memory-selection system. It does require a complete-enough diagnostic, strict redundancy/MDL checks, careful serialization of the new definition, and memory accounting.
5. **The binding constraint is memory, not CPU.** The current Stage XVIII-c peak is 13,967,290 bytes against a 16,000,000-byte ceiling: **2,032,710 bytes of headroom**. The fixed literal/quantity/atom tables alone are 8,725,241 bytes. A naive candidate search can exceed the headroom; the design must stream candidates and retain at most one definition plus a 512-byte packed truth table.
6. **Rule invention is not the fix for the Stage XVIII-c A4 regression.** A4 is about choosing between memories/choice laws when a law flips inside one world. Fable's audit attributes the regression mainly to missing choice rules in the memory used for a returning law, not to a missing prerequisite form. Invention would not address that and could add cost. Keep the two questions separate.
7. **Do the cheap diagnostic first.** Before building anything, replay a small set of existing traces and measure how often the current grammar is genuinely exhausted (empty version space on sound facts), as opposed to uncertain or search-limited. If genuine representational failures are rare, the scientific case for this direction is weak and the project should say so.

---

## 1. What Baby's current rule representation actually is

### 1.1 A finite, enumerable language

Baby's learner is not a neural network and does not learn representations by gradient descent. It maintains explicit facts and a finite set of candidate explanations. The current lineage is:

- **Stage XII** (`Project-Baby/stage12/learner.py`): the base language and the fact discipline.
- **Stage XIII** (`Project-Baby/stage13/learner.py`): a second tier of explanations over induced value sets.
- **Stage XIV** (`Project-Baby/stage14/learner.py`): belief testing, not a language change.
- **Stages XV–XVIII** (`Project-Baby/stage15b`, `stage17`, `stage18`): planning, persistence, memories, locks, and a third tier of explanations.
- **Stage XVIII-b/c** (`Project-Baby/stage18b/learner.py`, `stage18c/learner.py`, `stage18c/learner_branch.py`): established-vs-unverified knowledge and branching memories. These change *what is kept where*, not the rule language.

The objects are all over the 64 possible attribute triples and the 4,096 ordered pairs of triples. The Stage XIV audit independently enumerated "both languages over all 4,096 pairs" and agreed with the recorded reachability checker (`stage14/audit/AUDIT.md`, line 45). "Reachable" means expressible by the learner's own language with at most two conditions (`stage14/PROMOTION.md`, lines 68–71).

### 1.2 The four fixed languages

| Layer | What the programmer enumerated | Size (measured) | What it can express | What it cannot express |
|---|---|---|---|---|
| **Tier 1** — Stage XII `library()` | Every linear form `Σ c_i x_i = v` or `≡ v (mod 4)` over `(t0,t1,t2,u0,u1,u2)`, with `c_i ∈ {-1,0,1}`; per-attribute order; number of attributes differing | **6,141 unique literals**, 3,150,333 bytes | Chosen-pair sums, chosen-pair differences, totals, wrap-around residues, conjunctions of up to 3 literals | Products, ratios, order statistics (max/min/median), counts, multi-target/global relations, recursion |
| **Tier 2** — Stage XIII `terms()` / `induce()` | Every signed sum of the six values (with `e` and `-e` identified); accepted value sets induced as an interval, an explicit set, or a residue class; up to two such literals | **364 quantities**, 1,491,308 bytes; up to 300 explanations | Arbitrary value subsets of a fixed quantity basis: "total lower", "range", "residue", conjunctions of two | A **new** quantity not on the list; products; order statistics; relations over more than two targets |
| **Tier 3** — Stage XVIII `forms.atoms()` / `cover()` | Values of one attribute, sums/differences of two values, total difference; equality, width-1/2 intervals, thresholds, mod 2/4; DNF of up to 14 terms × 3 conditions, built by randomized set cover | **996 atoms**, 4,083,600 bytes; 9 covers per build | Several short conditions, exceptions, disjunctions; pairwise order comparisons; some "either/or" and "third condition" shapes | Still a fixed atom basis; products, order-statistic summaries (`max`/`argmax`), and global counts absent; construction is heuristic and capped |
| **Choice language** — Stage XII `Choices` | Table over a subset of attributes (8 key sets) plus a modular offset (64 offsets), or a single conditional exception `right = offset + base + delta·[condition]` | 8 × 64 base tables; 11,520 conditional forms | Modular choice laws with one exception | Two interacting exceptions, ordering conditions, products, learned feature interactions |

Sources: `stage12/learner.py` lines 33–68 (tier 1), 265–364 (choice); `stage13/learner.py` lines 18–105 (tier 2); `stage18/forms.py` lines 25–57, 99–154 (tier 3); `stage18/learner.py` lines 154–218 (forking and memory state).

**Important:** Tier 2 is already a limited form of constructive induction. Its docstring says: *"No comparison is supplied: equal, one lower, greater than, a range or a residue class are whatever the evidence shows."* (`stage13/learner.py`, lines 1–5). But the **quantity basis** is supplied: only the 364 signed sums are considered. Baby can induce *which values* of a supplied quantity count; she cannot induce a new quantity. That distinction is the heart of this proposal.

### 1.3 What is learned, what is supplied, and what is stored

- **Supplied:** the attribute interface, the arithmetic atom basis, the conjunction/DNF schemas, the cost weights, the choice-key/offset language, the construction heuristics, the memory constants, and the 16 MB cap.
- **Learned/selected:** which literals, which conjunctions, which value sets, which choice table, which memory, which facts.
- **Stored as fact:** only what an action has shown. `Relations.probability` returns 1 or 0 only for proven `yes`/`no` pairs; explanations stay strictly between (`stage12/learner.py`, lines 238–262). A failed action is attributed to a wrong choice only if every open target is provably not required (`stage12/learner.py`, lines 329–335).
- **Not stored:** the family name, seed, law flag, probe answers, or a proof trace. The Stage XI audit reproduced all 864 lifetimes with a scene object containing no family (`stage11/audit/AUDIT.md`, lines 183–189).

### 1.4 Stage XI: what failed, and what has changed

The Stage XI report and audit are unambiguous:

- C1 composition failed at **77.95%** pooled (needs 85%); `sealed` scored **33.5%** on `compose` and **34.2%** on `trap`; C3 failed; C7 failed with **321 false stored choice rules** for `baby`, all in `sealed` (`stage11/REPORT.md`, lines 11–25; `stage11/audit/AUDIT.md`, lines 16–25).
- The `sealed` prerequisite was: *other's pair sum is one lower than the target's pair sum, and the other's third attribute is a fixed wrap-around offset from the target's* (`stage11/sealed/family.py`, lines 25–30).
- The learner's language had per-attribute differences, the total over all three, and the number differing. It had **no sum over a chosen pair** and **no wrap-around difference**. The true rule was expressible in **0 of 24** seeds; all 72 `sealed` `baby` lifetimes ended with no surviving prerequisite hypothesis (`stage11/REPORT.md`, lines 30–48; audit lines 112–121).
- The false rules had the same cause: while wrong hypotheses still survived, they agreed that nothing could be blocking, so a blocked attempt was recorded as a wrong choice. The soundness of that step depended on the truth being expressible, and nothing checked that (`stage11/REPORT.md`, lines 45–48).
- The audit adds that `sealed` was not only failing probes: training success was **74.7%** in the last 30 stable episodes, and **47.9%** at depth three (`stage11/audit/AUDIT.md`, lines 124–129).
- The audit also weakened several apparent passes: `sealed` retention was still rising rather than retained; C4 recovery on tasks the change touches was 35 of 119 switches (29.4%), not 95.1%; and amended C5 passed only through a learner change made after it failed in development (`stage11/audit/AUDIT.md`, lines 54–99). These corrections do not change the representational conclusion, but they mean Stage XI was not a clean capability measurement.

What changed afterwards:

1. **The language was expanded.** Stage XII added every `±1` linear form and modular residue, which includes chosen-pair sums and wrap-around differences. Stage XIII added tier 2 (induced value sets over signed sums), which makes "total lower" and cross-attribute-match-plus-total-order expressible. Stage XVIII added tier 3 (short DNF conditions). Stage XII's `s2` failure ("total lower") was closed by Stage XIII: `f3` and `f7` have the same form as `s2` and scored **100%** (`stage13/REPORT.md`, lines 27–36).
2. **The attribution bug was closed.** Stage XII's fact discipline means only an action can establish a prerequisite or a choice; explanations never become 0/1. Stage XII reports **0 false stored choice rules and 0 false prerequisite facts** in all arms (`stage12/REPORT.md`, lines 21–22). Stage XIV's audit confirms **0 false stored choice rules and 0 false prerequisite facts** at every point, all arms (`stage14/audit/AUDIT.md`, lines 20, 46). Stage XVIII-b's single P6 failure was a memory-mixing error, not an attribution error (`stage18b/REPORT.md`, lines 33–44).
3. **The specific `sealed` rule is now expressible.** Using the committed `Sealed` family and the current `stage12.learner.library()`, I reproduced the exact `requires` relation for all 24 final seeds with two tier-1 literals: a chosen-pair sum difference and a mod-4 wrap-around difference. Both literals are present in the library; the conjunction matches exactly on all 4,096 ordered pairs (Appendix A).

**Conclusion for this section:** the reported Stage XI limitation should not be assumed to remain unchanged. The *specific* missing form is fixed. The *general* fixed-language limitation remains, but its empirical location has moved.

### 1.5 Where the current language still fails

The current Child learner is strong on worlds inside its documented language and weak outside it. The last measured results are from Stage XIV; the rule language is unchanged through Stage XVIII-c, but these worlds have not been rerun on the current learner. Treat them as the best available evidence, not a current measurement. The key qualification: Stage XIV's "reachable" means expressible with **at most two conditions** (`stage14/PROMOTION.md`, lines 68–71). The current Stage XVIII tier 3 allows three-condition DNF terms, so some worlds that were unreachable under the registered criterion may be expressible in the full current grammar. No current result settles that; it is a diagnostic question. The examples below are therefore evidence of a *practical* limit, not proof that the full current grammar cannot express them.

| World / shape | Last measured result (Stage XIV; language unchanged since) | Why it was outside the registered reachable language |
|---|---|---|
| `g4` — two-level rank `4·t[major]+t[minor]`, gap 1..3, and an odd difference on a third attribute | **7%** probe success (Stage XIV); Stage XIII also 7% | Needs a coefficient-4 weighted slot or an equivalent multi-term DNF. It is not expressible with ≤2 conditions. Tier 3 might express it as a 6-term DNF of 3-condition terms, but that is untested and the construction is heuristic. |
| `g5` — same group and slot `4·t[major]+t[minor]` one lower | **60%** (Stage XIV; Stage XIII 86%) | Same weighted-slot issue; group equality is expressible, but "previous slot" needs the slot difference. Not reachable with ≤2 conditions; tier 3 may or may not construct it. |
| `g6` — parent in a tree built by lowering the largest attribute (with a priority tie-break) | **69%** (Stage XIV; Stage XIII 90%) | Needs an order-statistic summary (`max`/`argmax`) and a structured "decrement that coordinate" relation. Tier 3 has pairwise order comparisons but caps a term at 3 conditions; the exact relation needs about five conditions per coordinate term. This is the cleanest genuine gap. |
| Hard lock shapes (Stage XVIII development): "third condition", "product", "same values reordered" | Third condition and reordering only partly learned; product and reordered shapes leave wrong beliefs | Fixed atom basis and capped DNF construction; product/reordering are not in the atom set |
| Complex choice exceptions (e.g., Stage XI `sealed` law B) | The exception can only be memorised, not generalised | The choice language has one conditional exception; interacting exceptions or ordering conditions are not representable |

Sources: `stage14/REPORT.md`, lines 33–38, 63–64; `stage14/audit/AUDIT.md`, lines 19–21; `stage18/DEVELOPMENT.md`, lines 126–150; `stage11/audit/AUDIT.md`, lines 93–94.

**A caution for the experiment.** If the current tier 3 can already express `g4`/`g5` with more conditions, then those worlds are not tests of *new predicates*; they are tests of search/construction. That is exactly what Phase 0 must distinguish. `g6` is the better first target because no tier has the `max`/`argmax` summary, and the 3-condition term cap cannot hold the full parent relation.

The Stage XIV audit also records that the Stage XIV learner is **worse** than Stage XIII outside the language on `g5` and `g6` (60% vs 86%, 69% vs 90%) because its belief-testing change disproves over-broad beliefs that used to help (`stage14/audit/AUDIT.md`, lines 98–117). This is a cost of the Child fix, not a language change, but it shows that being outside the language has practical consequences.

**A4 is a different problem.** The Stage XVIII-c branching learner keeps disputed laws in separate memories. It removes the P6 failure but regresses Stage XVI's old-law-return row to **0.764** against 0.85 (`stage18c/DEVELOPMENT.md`, lines 146–177, 204–214). Fable's audit says the regression is largely because a task is learned only into the settled `home` memory; when a task is acted from a kin memory, the needed choice rule is not learned there (`stage18c/audit/AUDIT_2.md`, lines 11–25). That is a memory-selection and choice-rule-learning issue; the audit's diagnosis is not about a missing prerequisite form. Rule invention would not fix A4.

---

## 2. Relevant research and its applicability

The literature is large; this section keeps only the parts that change the design.

| Approach | Core idea | What it would give Baby | What not to import |
|---|---|---|---|
| **Constructive induction** (Michalski 1983; Utgoff 1986; Wnek & Michalski 1994) | Iteratively change the representation space—add new attributes/features, remove or agglomerate values—then learn rules in the new space and evaluate on held-out examples | A principled loop: diagnose a representational failure, construct one feature, re-learn the rule, keep it only if held-out accuracy improves | AQ's specific rule language or its C4.5-era benchmarks; the *method* (hypothesis-driven feature construction + holdout) is what transfers |
| **Predicate invention** (Muggleton & Buntine 1988; Stahl 1993; Kramer 1995) | Extend the vocabulary with a new predicate defined by clauses over existing predicates; invert resolution, instantiate schemata, or refine clauses | A new binary predicate `P(t,u)` over target attribute pairs, reusable in several rules | Full inverse resolution (combinatorial, first-order); Baby is propositionalized over 4,096 pairs. Use the *idea* of a definition plus a use, not CIGOL's search |
| **Inductive logic programming / meta-interpretive learning** (Muggleton et al. 2015; Cropper & Dumančić 2022) | Learn logic programs from examples and background knowledge, including predicate invention and recursion | Joint learning of definitions and rules; a principled notion of background knowledge and compression | A Prolog/ASP runtime inside Baby's online loop. Too heavy for the CPU/memory budget; use an ILP solver only as an offline proposal oracle in development, if at all |
| **Failure-grounded predicate invention** (Cropper & Morel 2021a, 2021b — Popper/POPPI) | Use failures to constrain the hypothesis space; invent predicates only when the current program cannot explain the examples; reject candidates that violate constraints | The closest match: trigger on an empty/insufficient version space; use the facts that killed the current grammar to bias candidate generation; test candidates against held-out facts | Popper's batch setting and explicit positive/negative example sets. Baby's facts are online and action-proven; adapt the failure notion rather than porting the solver |
| **Joint representation + rule discovery / library learning** (Ellis et al. 2021 DreamCoder; Bowers et al. 2023 Stitch) | Discover reusable abstractions that compress a corpus of programs; alternate search and abstraction | A compression criterion and a "reuse across tasks" test; a guard against one-off, ad hoc predicates | Neural-guided search and large corpora. Baby's budget is local CPU, 16 MB, and small text worlds. Borrow the *compression* and *reuse* tests, not the architecture |
| **Theory refinement / explanation-based generalization** (Mitchell et al. 1986; Ourston & Mooney 1994) | Explain examples with a domain theory; revise faulty rules; add missing conditions or exceptions | A cheaper first response: if a simple refinement of an existing rule fits, do that instead of inventing a new predicate | Full EBG requires a strong domain theory and a proof trace; Baby has neither. Use "which rule is to blame?" as a diagnostic preference |
| **Minimum description length** (Rissanen 1978; Muggleton 1995) | Prefer the hypothesis that compresses data plus theory | A principled complexity penalty; a way to reject redundant or overcomplicated inventions | Exact MDL coding is overkill; a declared code-length proxy is enough if it is fixed before the run |
| **Creativity levels** (Boden 2004) | Combinatorial, exploratory, transformational creativity | A vocabulary for not overstating: this proposal is exploratory/combinatorial, not transformational | Claims that a bounded grammar search is "open-ended invention" |

### 2.1 The three most useful lessons

1. **Constructive induction is a loop, not a one-shot feature.** Wnek and Michalski's AQ17-HCI repeatedly learns a ruleset, analyzes the best rules, constructs new attributes from rule patterns, projects the examples into the new space, and repeats; the stopping condition is held-out accuracy or no improvement (Wnek & Michalski 1994, abstract and §3.3). Baby's current tiers are a *fixed* constructive-induction basis built once by the programmer. The proposed experiment would move one iteration of that loop inside the learner.
2. **Failure-grounded invention is the right trigger, but detection is hard.** Kramer (1995) emphasizes that demand-driven predicate invention must detect when the vocabulary is insufficient; in unrestricted first-order Horn logic this is undecidable, and even in fixed-size languages most systems use a heuristic. He also warns that invented predicates are often ad hoc, used once, and not generalized; compression, continuing learning, and human/independent evaluation are the suggested remedies. This directly shapes the design: bounded grammar, non-redundancy, use count, compression, and prospective generalization.
3. **Compression alone is not enough; generalization is the arbiter.** DreamCoder's abstractions are useful because they compress a corpus and transfer to new tasks. For Baby, a predicate that merely re-describes the facts that produced it is not an invention; it must predict held-out facts/tasks and be reusable. MDL ranks candidates; held-out interaction decides.

Two older mechanisms reinforce the same discipline. CHEF indexed planning failures for reuse (Hammond 1986), and counterexample-guided abstraction refinement refines an abstraction only when a failed proof demands it (Clarke et al. 2000). Both are failure-grounded; neither invents a new vocabulary by itself. Sutton's ICML-94 argument that constructive induction is a second-order effect within a single task, and must be based on continuing learning, is a reason to test one invention across many lifetimes and worlds rather than one task (Sutton 1994).

### 2.2 What the literature does **not** settle for Baby

- Whether a *propositionalized pair* representation can support meaningful predicate invention, or whether it degenerates into feature engineering. The honest answer is: it can support **bounded constructive induction** (new derived atoms/predicates), but not genuine first-order predicate invention with recursion or multi-object relations without a redesign.
- Whether a single invention can be distinguished from a programmer-supplied template. No test can prove "genuine" in isolation; the best one can do is a triangulation: non-redundancy, search trace, prospective generalization, shuffled-fact control, and independent audit.
- Whether the current grammar is the bottleneck on the project's actual worlds. That is an empirical question for Phase 0, not a literature question.

---

## 3. A minimal, scientifically defensible experimental architecture

### 3.1 Design principles

1. **Conservative extension.** The invented predicate is a new *feature/hypothesis*, never a fact. Existing facts and rules are untouched.
2. **Failure-grounded.** The trigger is an actual representational failure on sound, action-proven facts, not a schedule or a random feature generator.
3. **One invention.** At most one accepted predicate per lifetime; at most three proposals; one invention type per experimental stage.
4. **Prospective testing.** A candidate must predict facts/tasks it did not see when it was proposed, and at least one novel action outcome.
5. **Compression and reuse.** A candidate must simplify the rule system or be used in at least two independent rules/tasks; one-off definitions are rejected.
6. **No hidden law.** The proposer sees only attributes, goals, dials, actions, outcomes, and the learner's own facts. It never sees the family, seed, world label, probe flag, or evaluator law.
7. **Preserve abilities.** Where no trigger fires, behavior must be identical to the base learner. Where it fires, the full regression battery must still pass.
8. **Resource honesty.** Peak learned memory, search workspace, and CPU are measured; the 16 MB cap and local-CPU constraint are hard.

### 3.2 Trigger and diagnosis: insufficient evidence vs insufficient representation

This is the most important scientific part. Let:

- `F+` = proven positive pairs `(t,u)` ("u is required by t").
- `F-` = proven negative pairs ("u is not required by t").
- `S` = disjunctive constraints ("at least one of these is required").
- `G` = the current grammar (the finite set of literals/quantities/atoms and the allowed conjunction/DNF schemas).
- `H_G` = the set of rules in a **declared bounded fragment** of `G` (e.g., all conjunctions of ≤2 literals) consistent with `F+`, `F-`, and `S`. A truly complete search over all of `G` is not tractable for 3+ literals; the fragment must be stated.
- `C_G` = the rules the current **constructor** actually returns. `C_G ⊆ H_G` when the constructor is sound but incomplete.

The decision table:

| Observation | Diagnosis | Action |
|---|---|---|
| `F+ ∩ F- ≠ ∅`, or an `S` group is impossible, or facts contradict the memory's history | **Fact/attribution inconsistency** | Do not invent. Repair the memory or discard the suspect facts. |
| `H_G ≠ ∅` | **Representation adequate for the declared fragment** | Learn/test normally. If `C_G = ∅`, this is a search/construction failure; if predictions are broad, it is *insufficient evidence*, not a language failure. |
| `H_G = ∅`, but fewer than `E+` positives or `E-` negatives, or too few independent tasks | **Diagnosis not trustworthy / insufficient evidence** | Wait; actively test an informative pair; do not invent. More facts cannot fix a true empty version space, but with thin evidence the empty result is more likely a search artifact, noise, or an unlucky fact set. |
| `H_G = ∅`, facts are sound, and the failure persists across `W` new proofs/tasks | **Representation limitation relative to the declared fragment** | Propose at most one new predicate. |
| `H_G ≠ ∅` but the surviving rules disagree on many unobserved pairs | **Insufficient evidence / uncertainty** | Choose an informative test; do not invent. |

**Why emptiness is a strong signal.** Version spaces are monotone: adding a consistent fact can only remove hypotheses, never add them. If `H_G = ∅` for a sound fact set and a complete fragment search, then more facts cannot restore consistency. "Insufficient evidence" is therefore not a valid explanation for emptiness in that case. It *is* a valid explanation when the version space is non-empty but broad, when the fact set is too small to trust the diagnosis, or when the constructor—not the grammar—failed to find a rule that exists in `H_G`.

**Why not trigger when a rule exists but is complex?** That is a compression/utility claim, not a representational-necessity claim. A new predicate might compress a large but expressible rule, and that is scientifically interesting, but it confounds "the language cannot express this" with "the language can express it only verbosely." The first experiment should keep the trigger narrow; compression-driven invention is a separate stage.

**Caveats that must be handled explicitly:**

- **Sound facts only.** Use only facts from the settled `home` memory; never pending/unverified tasks, never facts learned while searching for a world, never facts from another world. Stage XVIII's misfiling and Stage XVIII-b's P6 failure show how quickly a wrong fact can poison memory (`stage18/DEVELOPMENT.md`, lines 92–121; `stage18b/REPORT.md`, lines 33–44).
- **Complete-enough search.** The current constructor is heuristic: `_construct` uses `MAX_PAIRS = 60,000`, a top-1,500 covering set, and a top-300 narrow set for three-part rules (`stage12/learner.py`, lines 164–199). "No hypothesis" from that constructor is not proof of representational failure. The diagnostic must run a bounded completeness check—at minimum all conjunctions of ≤2 literals over the fact set, which is tractable with bitsets—and report the fragment searched.
- **Fact consistency.** Check `F+ ∩ F-`, each `S` group, and the memory's history. If the facts are inconsistent, the correct response is repair, not invention.
- **Persistence.** Require the failure to survive `W` new proofs or at least two independent tasks, so a single anomalous episode does not trigger a language change.
- **Do not trigger while searching.** Only a settled memory with an established world model is eligible. This avoids inventing from another world's facts.

### 3.3 Candidate generation from legitimately observable information

**Inputs allowed:** attribute tuples of targets, goals, dials, action/outcome history, proven facts, and the learner's own hypothesis-space status.  
**Inputs forbidden:** family name, seed, world label, `changed` flag, probe flag, evaluator `requires`, target indices, scene order, task IDs, future outcomes.

**Meta-grammar `M` (supplied, declared, versioned):**

- **Base atoms and derived quantities:** the existing 996 tier-3 atoms (linear forms, intervals, thresholds, mod 2/4, totals) plus a small set of generic derived quantities and the atoms built from them:
  - intra-target order: `t[k] ≥ t[j]`, `t[k] > t[j]`, `argmax(t) = k`, `argmin(t) = k`, `max(t)`, `min(t)`, `sum(t)`, `range(t)`;
  - cross-target order statistics: `max(t) − max(u) = d`, `min(t) − min(u) = d`, `argmax(t) = argmax(u)`;
  - absolute differences and counts: `|t[k] − u[k]| = d`, number of coordinates where `t > u`;
  - optionally, small-integer weighted slots: `Σ w[k]·t[k]` with `w[k] ∈ {0..4}` (needed for g4/g5-like laws; this is a declared grammar extension, not a discovered primitive).
- **Definitions `D(t,u)`:**
  - `A1 ∧ A2`, `A1 ∨ A2`, or `A1 ∧ ¬A2` for atoms `A1, A2`;
  - or `q(t,u) ∈ S`, where `q` is one derived quantity and `S` is an induced value set (interval, set, or residue).
- **Caps:** ≤2 atoms, ≤1 new derived quantity, ≤2 constants, no recursion, no target identity, no full-tuple lookup; constants must lie in the observed attribute range and be supported by at least two facts.

**Failure-driven search:**

1. Compute the **residue**: positives not covered by any `G` rule, negatives covered by the best `G` rule, and pairs where `G` is silent/uncertain.
2. Score each atom by how well it separates residue positives from residue negatives (information gain or cover precision).
3. Keep the top `k` atoms (e.g., 20); enumerate their pairwise conjunctions/disjunctions; add single derived quantities with induced value sets.
4. Evaluate each candidate jointly with a rule using it: search for a conjunction of `D` plus ≤2 `G` literals that covers `F+`, excludes `F-`, and satisfies `S`.
5. Keep the top 8 candidates by consistency, simplicity, and residue coverage. Stop at ≤10,000 candidates or a CPU cap.

This is **not** a random feature generator: the search is driven by the facts that the current language cannot explain. That is the "failure-grounded" part.

**What is invented vs supplied:**

- **Supplied:** the atom types, the operators, the size caps, the cost function, the trigger thresholds, the test protocol.
- **Discovered:** which atoms/quantities, which constants, which composition, the definition itself, whether it is useful, and the rule that uses it.
- **Not discovered:** new observables, new arithmetic primitives, recursion, multi-object/global relations, or a new grammar. Do not claim those.

### 3.4 Testing and acceptance

A candidate `D` and a rule `r` using `D` are accepted only if **all** of the following hold (thresholds are proposed; the owner should freeze them before any fresh world):

| Test | Proposed criterion | Why |
|---|---|---|
| **Consistency** | `r` covers all `F+`, excludes all `F-`, satisfies all `S` | Basic adequacy |
| **Prospective holdout** | `r` predicts ≥90% of facts proven in the next `H` tasks (not used in the proposal), with at least `m` held-out positives and `m` negatives; no contradiction | Generalization beyond the producing experience |
| **Novel action test** | At least one pair/task where `D` predicts differently from the best `G` rule, tested by action, confirms `D` | Interaction, not just fitting |
| **Non-redundancy** | `D` is not extensionally equivalent to any single `G` literal or any conjunction of ≤2 `G` literals on all 4,096 pairs; and `r` is not merely a re-description of a `G`-only rule | Reject renaming/predefined combinations |
| **Compression / simplicity** | `L(D) + L(r) + L(exceptions)` is below `L(F+,F-)` by a declared margin; or `r` uses at least one fewer literal than the best `G`-only cover in ≥2 tasks | Reject overcomplicated inventions |
| **Reuse** | `D` is used in ≥2 distinct rules/tasks, or yields a net gain across ≥2 independent fact batches | Reject one-off/ad hoc predicates |
| **Stability** | The same candidate (or an equivalent definition) is found in ≥80% of bootstrap resamples of the facts | Reject chance patterns |
| **Cost** | Search CPU and peak memory within caps; one accepted invention per lifetime | Resource constraints |
| **Preservation** | No false established facts; no regression on the existing battery; behavior identical where no trigger fires | Preserve knowledge/abilities |

**Rejection reasons to log:** inconsistent, insufficient holdout, no novel test, redundant, too complex, one-use, unstable, over budget, regression, fact suspect. A rejected candidate is not stored.

Non-redundancy is relative to the declared comparison fragment. If `D` turns out to be equivalent to a three-literal conjunction that the existing constructor could in principle build, label it **level 1** (a new rule combination), not level 2 (a new predicate). The truth-table check should use the largest fragment that is computationally honest; do not claim non-redundancy against a fragment chosen to make the claim true.

### 3.5 Integration, preservation, and rollback

The minimal integration point is `Relations`:

- Store the accepted definition as a small AST **per learner**, not in the global `library()`. The global library is shared by all learners and rebuilt at import; adding to it would leak across lifetimes and complicate determinism.
- Materialize a packed truth table (512 bytes for 4,096 bits) on demand; use it in `_construct`/`hypotheses`/`probability` exactly like an extra literal.
- **Never** add `D` to `yes`/`no`. `D` is a feature; a rule using it is still a hypothesis. `probability` must remain strictly between 0 and 1 for hypotheses. Failure attribution must still require that every open target is provably not required.
- Forking a memory shares the immutable definition; truth tables are recomputed lazily. The definition is small; the table is 512 bytes per learner (or 4 KB if bool).
- If a later fact contradicts the rule using `D`, remove that rule/hypothesis and its uses; keep the facts and the definition available for a future rule. Log the retraction. Do not delete facts.
- **No-trigger equivalence:** on a fixed corpus where the base grammar never dies, every action, fact, and answer must be identical to the base learner. This is the strongest preservation test.
- **Regression battery:** Stage XIV `alpha`/`beta`/`toddler`/`g1`–`g8` probes, Stage XVI A4, Stage XVIII P1–P10, and the unit tests. Any material drop is a rejection of the invention.

### 3.6 One-invention budget

- At most **one accepted predicate per lifetime**.
- At most **three proposals** per lifetime; after an acceptance, stop proposing.
- One **invention type** per experimental stage (predicate invention; not predicate + new connective).
- If the trigger recurs after acceptance, log "deferred" and continue with the current language. This bounds complexity and makes attribution possible.
- The formal stage tests the *mechanism*, not a particular predicate; different lifetimes may discover different definitions.

**Predicate invention vs a new rule-combination form.** The brief allows one new predicate *or* one new rule-combination form. This proposal chooses **predicate invention** for the first experiment because its trigger, non-redundancy test, and generalization test are cleaner. A new combination form—for example, learning `R unless E` (an exception operator) or a new aggregation—is a change to the hypothesis language itself, not just the atom set. It is a larger claim and should be a separate experiment with the same trigger/test/controls. Do not mix the two in one stage; that would make attribution impossible.

### 3.7 Worked example: a g6-like order-statistic predicate

`g6`'s law is "the other target is the parent obtained by lowering the largest attribute by one" (`stage14/REPORT.md`, line 38). The current grammar has no `max`/`argmax` summary, and its tier-3 terms are capped at 3 conditions; the exact relation needs a disjunction over the largest coordinate with about five conditions per term. A level-2 invention could add the summary:

- Derived quantity: `argmax(t)` (which coordinate is largest; ties broken by a declared order).
- Candidate definition: `D(t,u) := argmax(t) = k ∧ u[k] = t[k] − 1 ∧ ∀j≠k u[j] = t[j]`.
- Since `k` ranges over 3 coordinates, the definition is a 3-term disjunction; each term is a conjunction of order/equality atoms.

That full definition is well beyond the proposed ≤2-atom cap; it illustrates why `g6` is an ambitious target. A first experiment should choose a simpler order-statistic target, e.g.:

- `D(t,u) := (max(t) − max(u) = 1) ∧ (differ(t,u) = 1)`.

That is a genuine new derived quantity (`max`) composed with an existing literal. It is outside the current 364 quantities, but inside a declared meta-grammar with order statistics. The rule using it must still be learned and tested; `D` alone is not a rule.

**Honesty:** if the meta-grammar is extended with `max`/`argmax` specifically because the experimenter knows `g6`, that extension is programmer-supplied. The formal evaluation must use a *generic* order-statistic atom set and fresh worlds, and must report that the atom set was supplied. The claim is "Baby constructed a new predicate from supplied primitives," not "Baby invented the concept of a maximum."

---

## 4. Proposed evaluation comparing Baby with and without rule invention

### 4.1 Arms

| Arm | What it is | What it controls |
|---|---|---|
| **Base** | Current frozen learner, no invention | The status quo |
| **Invent** | Base + bounded invention, one predicate per lifetime | The proposed capability |
| **Oracle** | Base + the true missing predicate supplied directly, no search | The ceiling of having the representation; separates search from representation |
| **Random** | Base + the same search budget, but candidate definitions sampled randomly from `M` and accepted by the same tests | Extra compute/capacity control |
| **Shuffled** | Invent enabled, but the facts' yes/no labels are shuffled (preserving counts) before proposal | False-discovery control |
| **No-trigger** | Invent module present but never triggered | Program-equivalence control; must be identical to Base |

### 4.2 Worlds and units

- **Development (now):** used worlds only, chosen because the base grammar is known to be exhausted and the missing form is known. `g6` is the cleanest development target (order statistic, absent from every tier). `g4`/`g5` are weaker targets: they were unreachable under the ≤2-condition criterion, but tier 3 may already express them with a multi-term DNF; if so, they test search, not new predicates. Do not treat used worlds as evidence.
- **Pilot:** 3 worlds × 3 seeds, descriptive; check that the mechanism triggers, proposes sensible candidates, and does not regress.
- **Formal (only after owner approval):** fresh worlds written by independent authors; at least one world outside `G` but inside `M`; at least one outside both (honest failure); novelty checked mechanically; at least 24 lifetimes per cell, 54+ for rare integrity faults; seeds reserved in advance.
- **Paired design:** same world, seed, task stream, and budgets across arms. The only difference is the learner/invention module.
- **No formal worlds are generated now.** This is a proposal.

### 4.3 Metrics

| Category | Metric | Why |
|---|---|---|
| **Primary** | Held-out task success on worlds outside `G` but inside `M` | Does the new representation solve tasks the base cannot? |
| **Sample efficiency** | Tasks/actions to 90%; facts needed to trigger; time to first correct prediction | Does it learn faster, not just eventually? |
| **Generalization** | Accuracy on unseen pairs; success on unseen tasks; later, a fresh world with the same abstract form | Beyond the producing experience |
| **Compression** | Description length of facts + rules; number of hypotheses; uses per predicate | Is the invention simple and reusable? |
| **Integrity** | False established facts (P6/H8); false choice rules; false beliefs separately; candidate precision | No false knowledge; false beliefs are allowed but must be tested |
| **Preservation** | Stage XIV/XVIII regression battery; no-trigger equivalence; memory cap | Does it break what she can already do? |
| **Cost** | CPU seconds, peak learned memory, peak search workspace, candidate count, acceptance rate | Resource constraints |
| **Authenticity** | Fraction of accepted definitions that are non-redundant, used ≥2 times, and prospectively confirmed; level on the form-novelty ladder | Distinguish invention from template instantiation |

### 4.4 Statistics and decision rules

- Primary endpoint: paired difference in held-out task success (Invent − Base), bootstrap over lifetimes, 95% interval; require the lower bound > 0 and a preregistered minimum effect (e.g., +10 points).
- Non-inferiority on preserved abilities: no drop beyond a small equivalence margin (e.g., 2 points), with the lower bound above −2.
- Integrity: zero false established facts; report exact counts and lifetimes. With 24 lifetimes, a 1/54 rate is not well estimated; use 54+ for the integrity claim.
- Secondary endpoints (sample efficiency, compression, candidate precision) are reported with intervals and labeled exploratory; do not turn them into post-hoc gates.
- Multiple comparisons: one primary endpoint; Holm-correct the secondary family or label exploratory.
- Report every lifetime, including failures; no cherry-picking.

### 4.5 What would falsify the proposal

- **Invent ≈ Base** on all worlds outside `G`: the mechanism does not help.
- **Oracle ≈ Base**: the representation was not the bottleneck; the failure is search/evidence, not language.
- **Random ≈ Invent**: the gain is extra compute/capacity, not the failure-grounded search.
- **Shuffled produces accepted candidates**: the tests are too weak; false discovery.
- **Accepted candidates are redundant/one-use**: the invention is not real.
- **Held-out performance fails**: the candidate memorized the producing facts.
- **Any false established fact or regression**: the integrity/preservation conditions fail.
- **Memory/CPU over cap**: not feasible under the project constraints.

A well-reported negative result is valuable: it would show that the current grammar is adequate for the tested worlds, or that bounded invention does not generalize, and the project should not claim representational invention.

---

## 5. Controls against memorization, hidden-rule leakage, excessive complexity, and false knowledge

| Threat | Control | Evidence to record |
|---|---|---|
| **Hidden law leakage** | Proposer is a pure function of facts/attributes/goals/dials/history; no family, seed, world label, probe flag, or evaluator law. Run with a scene object that has no family; static import guard; independent audit | Input hashes; candidate AST; replay; code path audit; the Stage XI audit's "scene with no family" method as precedent (`stage11/audit/AUDIT.md`, lines 183–189) |
| **Target-identity memorization** | AST cannot reference target index, scene order, task ID, or time; only attribute tuples and pair roles. Permute target order and verify the same definition/decisions (up to pair roles); apply attribute-coordinate permutations and verify the definition transforms equivariantly rather than hard-coding a coordinate | Permutation test results; AST schema check |
| **Lookup-table memorization** | Reject definitions that pin a full tuple or >2 constants; require compact expression; hold out target tuples | Definition size; held-out tuple accuracy |
| **Programmer-supplied template** | Declare the meta-grammar as supplied; require either a **composition** or a **new derived quantity**, not a single existing atom from a fixed list; use non-redundancy, search trace, shuffled-fact control, and independent audit. Report the form-novelty level | Meta-grammar version; search trace; non-redundancy check; auditor sign-off |
| **Redundancy** | Truth-table equivalence against every `G` literal and every ≤2-literal conjunction on all 4,096 pairs; prefer the simpler `G`-only rule if one exists | Equivalence certificate; simpler-rule search |
| **Excessive complexity** | MDL proxy; ≤2 atoms/≤1 quantity/≤2 constants; one accepted invention; require ≥2 uses or net compression | Cost breakdown; use count; compression gain |
| **Overfitting** | Prospective holdout; bootstrap stability; active novel test; later fresh worlds | Holdout accuracy; bootstrap frequency; novel-test log |
| **False knowledge** | Invented predicate is never a fact; facts only from actions; `probability` strictly between 0/1 for hypotheses; failure attribution only when all open targets are proven non-required; P6/H8 checks | Fact audit; `yes`/`no` counts before/after; P6/H8 results |
| **Memory misfiling** | Only settled `home` memory; no pending/unverified facts; fact audit against the memory's history; do not invent while searching | Memory state; fact provenance; search-state check |
| **Regression** | No-trigger equivalence; full Stage XIV/XVIII battery; rollback on any material drop | Action-by-action equivalence; battery results |
| **Resource blowup** | Hard caps on candidates, time, workspace, memory; abort and log | Peak bytes; CPU; candidate count |
| **Cherry-picking** | Preregister one primary endpoint and the trigger/acceptance rules before fresh worlds; report all lifetimes; independent audit | Registration commit; raw records; audit |
| **Search failure mislabeled as representation** | Bounded complete search over ≤2-literal conjunctions; report the fragment; if a `G` rule exists, do not invent | Completeness check output |
| **Insufficient evidence mislabeled** | `H_G` non-empty test; minimum facts/tasks; persistence; active test | Version-space size; fact counts |
| **Non-determinism** | Fixed candidate ordering/seed; no hash-order dependence; replay | Repeat-run identity |

**A note on "genuine invention."** No single control proves it. The defensible claim is a conjunction: the base language cannot express the rule (mechanical reachability check), the definition was found by search over a declared meta-grammar (search trace), it is non-redundant (truth-table check), it predicts held-out facts/actions (prospective test), and it is reused/compresses (MDL/use count). Report the level on the ladder:

| Level | What it is | Current status | Permissible claim |
|---|---|---|---|
| 0 | Choose an existing literal | Base learner | Selection |
| 1 | New conjunction/DNF of existing literals not found by the constructor | Tier 1/3 can do some | New rule combination, not a new predicate |
| 2 | New derived quantity/atom (order statistic, product, count) composed into a predicate | Not current | Bounded constructive induction / predicate invention |
| 3 | New primitive/operator/grammar (recursion, multi-object, new arithmetic) | Not current | Transformational; requires redesign |

The proposed experiment targets **level 2**. Do not describe it as level 3 or as open-ended invention.

---

## 6. Estimated computational and memory requirements

### 6.1 Measured fixed tables (current code)

| Table | Size |
|---|---:|
| Tier-1 literals: 6,141 × 512 B packed + costs | 3,150,333 B |
| Tier-2 quantities: 364 × 4,096 int8 + parts | 1,491,308 B |
| Tier-3 atoms: 996 × 4,096 bool + costs | 4,083,600 B |
| **Fixed total** | **8,725,241 B** |
| Current Stage XVIII-c peak learned memory | **13,967,290 B** |
| **Headroom to 16,000,000 B** | **2,032,710 B** |
| Implied learner state (difference) | ~5,242,049 B |

The fixed-table sizes were measured on the committed code on 2 December 2026 (Appendix A); the peak is from the Stage XVIII-c comparison (`stage18c/DEVELOPMENT.md`, line 68; Stage XVIII-b reports the same 13,967,238 B, `stage18b/REPORT.md`, line 22). Re-measure after the Stage XVIII-c reproduction; the headroom is the binding number.

### 6.2 Incremental cost of one invention

| Item | Estimate | Note |
|---|---:|---|
| Definition AST | <1 KB | Small expression tree |
| Packed truth table | 512 B | 4,096 bits |
| Optional bool table | 4 KB | Only if needed |
| Per-memory copies | ≤54 × 512 B ≈ 27 KB | 6 memories × up to 9 forks (history); share immutable definition where possible |
| Search workspace | 0.1–3 MB | Depends on beam size; **must be streamed/capped** |
| CPU per trigger | 0.2–5 s | 996 atoms, residue-filtered beam; measure |
| Triggers per lifetime | ≤3 proposals, ≤1 accepted | Design cap |
| Extra formal-run time | Minutes | Current studies run in 21–30 min; invention adds little |

### 6.3 The binding constraint

The naive search over all pairs of 6,141 tier-1 literals is ~18.8 million candidates; evaluated on 500 facts, that is ~9.4 billion bit operations and a multi-megabyte score array. That can exceed the 2.03 MB headroom. The design must:

- Use the **residue-filtered** atom set (top ~20 atoms), not all 6,141 literals; or use the 996 tier-3 atoms, not the 6,141 tier-1 literals.
- Stream candidates and keep only the top 8; do not retain a full score matrix.
- Cap the workspace at ~1 MB; if a run needs more, run the proposal in a separate process and report **peak process memory** honestly, not just "learned memory."
- Re-measure the current Stage XVIII-c learner before integration; its memory may differ from the XVIII-b figure.
- If headroom is below ~1 MB, do not build the overlay; reduce the fixed tables or stop.

**CPU is not the main risk.** The project's studies are small; a bounded beam search is seconds per trigger. The risk is memory and the completeness check.

---

## 7. Prioritized implementation plan

This is a research plan, not an approved build. Each phase has a go/no-go.

### Phase 0 — Diagnostic only (highest priority, cheapest)

**Goal:** measure whether the current grammar is genuinely exhausted on existing traces, and classify why.

- Replay a small set of committed Stage XIV/XVIII lifetimes with the frozen learner, instrumenting `Relations`: `len(yes)`, `len(no)`, `len(some)`, `tier()`, `dead_at`, `built`, `widest`, whether `_construct` returned empty, whether `third()` is `None`.
- Classify each task: adequate; uncertain; empty-early (too few facts); empty-late (representation candidate); inconsistent; search-limited.
- Sample the empty-late cases and ask whether a plausible missing form exists.
- **Go/no-go:** if genuine empty-late failures are rare (e.g., <1 per 10 lifetimes), stop or narrow the claim. If they are common on the target worlds, proceed.

**Why first:** it is read-only, cheap, and decisive. It prevents building a mechanism for a problem the current grammar does not actually have.

### Phase 1 — Offline candidate generator

- Implement `diagnose.py` (facts only) and `propose.py` (residue-driven search over the declared meta-grammar) as standalone modules; no learner changes.
- Run on recorded facts from used worlds where the law is known; measure candidate precision/recall, redundancy rate, and false candidates on shuffled facts.
- Implement the truth-table equivalence and MDL/use-count checks.
- **Go/no-go:** the generator must find a non-redundant candidate from facts alone in at least half of the known empty-grammar cases, with zero accepted candidates on shuffled controls. If it cannot, the meta-grammar or the trigger is wrong; do not integrate.

### Phase 2 — Overlay integration and preservation

- Add the per-learner definition/truth-table overlay at `Relations`; never touch the global library.
- Implement prospective holdout, active novel test, acceptance/rejection logging, rollback.
- Unit tests: no fact changes; no false facts; no family access; target-order permutation; determinism; memory cap; no-trigger equivalence.
- **Go/no-go:** no-trigger behavior is bit-identical; memory/CPU within caps; unit tests pass.

### Phase 3 — Development pilot on used worlds

- 3 worlds × 3 seeds, arms Base/Invent/Oracle/Random/Shuffled/No-trigger; paired tasks.
- Primary descriptive question: does Invent improve held-out success over Base, and approach Oracle, without false facts?
- Inspect every accepted definition; classify level; check for template leakage.
- **Go/no-go:** a credible signal, no integrity failure, no regression; otherwise stop and report the null.

### Phase 4 — Development study and freeze

- 6 seeds × 4 worlds; preregister the primary endpoint, trigger thresholds, acceptance rules, and the meta-grammar; freeze the learner before fresh worlds.
- Run the full comparison, replay, repeat run, and regression battery.
- Independent audit of code, candidate definitions, and records.

### Phase 5 — Formal evaluation (owner approval only)

- Fresh worlds by independent authors; at least one outside `G` but inside `M`; one outside both; mechanical novelty check.
- Register the protocol; run once; audit; report all outcomes. No promotion is implied.

**Order matters:** diagnostic → offline generator → overlay → pilot → formal. Do not start with integration.

**Stop point:** no implementation begins until the owner approves at least Phase 0. This document stops at the proposal.

---

## 8. Fundamental limitations and unresolved questions

1. **Grounding.** Baby cannot invent a new observable. Every "new" predicate is a recombination of supplied features. This is the difference between exploratory/combinatorial creativity and transformational creativity (Boden 2004). A true new primitive (e.g., a new sensory channel, a new arithmetic operation) would require a redesign of the interface and the learner.
2. **Identifiability.** Finite facts underdetermine the definition. Many predicates fit; the "true" one is not identifiable. Generalization is the only arbiter, and it is distribution-dependent. A candidate that predicts held-out facts may still be wrong for the world's true law.
3. **Search vs representation.** The current constructor is heuristic. "No hypothesis" may mean the search was incomplete, not that the language is inadequate. The diagnostic must distinguish these; otherwise the trigger is unsound.
4. **Insufficient evidence.** A non-empty but broad version space is not a representation failure. Active testing, not invention, is the right response. The monotonicity argument only applies when the facts are sound and the search is complete.
5. **Noise and misfiling.** Facts can be wrong because of memory mixing. Inventing from corrupted facts is dangerous. Only settled memories, fact audits, and no pending tasks.
6. **Catastrophic revision.** A later fact may invalidate the rule using the invented predicate. Retracting its uses without losing knowledge is nontrivial; conservative extension and rollback help, but the learner may have built choice rules on it.
7. **Evaluation contamination.** The experimenter knows the missing form; the meta-grammar may be tailored. Fresh worlds, independent authors, a declared meta-grammar, and a shuffled-fact control are necessary but not sufficient. A single success is an existence proof, not a general capability.
8. **Scale.** The pairwise 4,096-pair representation cannot express multi-object/global relations (rank over the scene, "only", "all", counts over the scene), recursion, or transitive closure. Those are level 3 and out of scope. `g4`/`g5` are a narrower and unresolved case: tier 3 may already express them with multi-term DNF; if it cannot, they need a coefficient-4 weighted slot, which is level 2 only if the meta-grammar allows small integer coefficients.
9. **Choice rules.** The choice language is separate and hand-built. Inventing prerequisite predicates may not help choice-rule failures (e.g., the `sealed` law B exception). A separate choice-rule invention experiment would be needed.
10. **A4.** The Stage XVIII-c regression is about memory selection/choice-rule learning, not representation. Rule invention is orthogonal and should not be sold as a fix.
11. **Resource.** The 2.03 MB headroom is tight. A search that fits in CPU may not fit in memory; a separate process does not make the memory disappear. Measure peak RSS, not only "learned memory."
12. **Claim discipline.** "Baby invented a predicate" is defensible only with the full conjunction of controls. "Baby invented a new concept/language" is not. The report should use "bounded constructive induction within a supplied meta-grammar."

### Unresolved questions worth answering before a formal run

- How often is `H_G` actually empty on sound facts in the project's worlds?
- Is the empty case usually a missing *atom* (level 2), a missing *combination* (level 1), or a missing *multi-object/global* relation (level 3)?
- Can a candidate found from a few hundred facts predict held-out facts at ≥90%, or does the fact set underdetermine it?
- Does the oracle predicate improve over base on the same worlds? If not, representation is not the bottleneck.
- Does the extra capacity of the meta-grammar cause false discoveries on shuffled facts?
- Does the invention survive a change of world/seed, or is it a one-world artifact?
- Does the memory cap hold after forking and history duplication?

---

## 9. Feasibility verdict

**Within the current architecture:**

- **Feasible:** a bounded level-1/2 constructive-induction overlay at the `Relations` boundary, one predicate per lifetime, on used worlds, with strict diagnosis, non-redundancy, prospective testing, and memory caps. It does not require changing the environment, the 4,096-pair representation, the fact discipline, the memory-selection system, or the choice language. The main engineering work is the diagnostic/completeness check, the definition serialization, and the search/acceptance pipeline.
- **Not feasible without substantial redesign:** level 3 — new primitives, scene-level order statistics/aggregates, multi-object/global relations, recursion, transitive closure, or a learned choice grammar. Those require changing `TUPLES`/`pair_id`, the truth-table representation, the environment interface, and the memory/accounting model. Do not bundle them into this experiment.
- **Not a fix for A4:** the Stage XVIII-c regression is a memory-selection/choice-rule problem; the audit's diagnosis is not a missing prerequisite form. Invention would add cost without addressing the cause.

**Recommendation:** run Phase 0 first. If the diagnostic shows genuine, recurring representational failures on sound facts, build the level-2 overlay and test it on used worlds. If it does not, report that the current grammar is adequate for the tested worlds and redirect the effort to the A4 memory/choice-rule question.

---

## 10. Plain-English conclusion

Today Baby can learn *which* of the descriptions her designers built fits the world, but when none of them fits she stops generalizing and keeps isolated facts. The Stage XI `sealed` rule was one such case; that particular gap has since been closed by expanding her language. The general gap remains: she cannot coin a new intermediate description—for example, "this target comes first because it is the one-step smaller neighbour under a particular ordering of features"—and then use it to solve and explain many tasks.

A bounded experiment could let her propose **one** such description from her own observations, test it by predicting what happens next, keep it only if it generalizes beyond the tasks that produced it and simplifies what she knows, and never treat it as a proven fact until an action proves it. That would be a modest but real step from *selecting among supplied rules* to *constructing a new rule form from experience*. It would not be open-ended invention, it would not create a new primitive or a new language, and it would not fix the current Stage XVIII-c regression. Those are separate, larger questions.

The scientific value is in the discipline: a clear trigger, a declared meta-grammar, a non-redundancy test, prospective generalization, and controls that make it hard to mistake a programmer-supplied template for a discovery.

---

## Appendix A — Static verification of the Stage XI `sealed` rule

**What was run.** A read-only script imported the committed modules, measured the fixed tables, and checked whether the `sealed` prerequisite is expressible in the current Stage XII tier-1 library. It did not run a learner, generate a world, or touch the Project-Baby checkout.

**Result:**

```
pairs 4096
tier1 literals 6141 packed bytes 3144192 cost bytes 6141 library_bytes 3150333
tier2 quantities 364 value bytes 1490944 part bytes 364 term_bytes 1491308
tier3 atoms 996 truth bytes 4079616 cost bytes 3984 atom_bytes 4083600
fixed-table total bytes 8725241
seed 40001 a,b,c,off 1 0 2 3 rule reproduced exactly: True l1 in library: True l2 in library: True
seeds with exact 2-literal tier-1 form: 24 of 24
```

**Construction.** For each seed, let `a,b,c,off` be the committed `Sealed` parameters. The rule is:

- `other[a] + other[b] == target[a] + target[b] − 1`
- `other[c] == (target[c] + off) mod 4`

The first is the tier-1 literal with coefficients `+1` on `target[a]`, `+1` on `target[b]`, `−1` on `other[a]`, `−1` on `other[b]`, equal to `1`. The second is the tier-1 literal with `+1` on `target[c]`, `−1` on `other[c]`, equal to `(−off) mod 4`. Both truth tables are present in `stage12.learner.library()`; their conjunction matches `Sealed.requires` exactly on all 4,096 ordered pairs, excluding the diagonal, for all 24 final seeds.

The check, in outline:

```python
# row_literal(coeff, c, mod=None): truth over the 4,096 ordered pairs
#   (t0,t1,t2,u0,u1,u2), diagonal excluded
l1 = row_literal([... +1 at t[a], +1 at t[b], -1 at u[a], -1 at u[b] ...], 1)
l2 = row_literal([... +1 at t[c], -1 at u[c] ...], (-off) % 4, mod=4)
assert in_library(l1) and in_library(l2)
assert np.array_equal(l1 & l2, exact_requires)   # exact_requires from Sealed.requires
```

**Interpretation.** The specific representational limitation reported in Stage XI is fixed. The current architecture still has a finite, supplied language; that general limitation is discussed in §1.5 and §8.

---

## Appendix B — Code map

| File | Relevant content |
|---|---|
| `Project-Baby/stage11/REPORT.md` | C1/C3/C7 failure; sealed explanation; 321 false rules |
| `Project-Baby/stage11/audit/AUDIT.md` | Independent recomputation; false-rule cause; reachability; probes |
| `Project-Baby/stage11/sealed/family.py` | The sealed prerequisite and choice laws |
| `Project-Baby/stage12/learner.py` | Tier-1 `library()` (33–68); `Relations` facts/construction (87–262); choice language (265–364); failure attribution (329–335) |
| `Project-Baby/stage13/learner.py` | Tier-2 quantities (18–27); value-set induction (39–105); `Tiered` (121–…) |
| `Project-Baby/stage14/learner.py` | Belief testing (not a language change) |
| `Project-Baby/stage14/REPORT.md` | g4/g5/g6 results; reachability limits |
| `Project-Baby/stage14/PROMOTION.md` | Child scope: "reachable" means ≤2 conditions; outside language 7–69% |
| `Project-Baby/stage18/forms.py` | Tier-3 atoms (25–57); DNF cover (64–97); `Broad` (99–154) |
| `Project-Baby/stage18/learner.py` | Memories, borrowing, forking (154–218); memory constants |
| `Project-Baby/stage18/DEVELOPMENT.md` | Hard lock shapes; twin limit; what was tried |
| `Project-Baby/stage18b/REPORT.md` | P6 failure: one false fact via memory mixing |
| `Project-Baby/stage18c/DEVELOPMENT.md` | Branching learner; P6 0/54; A4 0.764; return test |
| `Project-Baby/stage18c/learner_branch.py` | Branching rule; no language change |
| `Project-Baby/stage18c/audit/AUDIT_2.md` | A4 diagnosis: missing choice rules in the settled memory |
| `Project-Baby/stage18/run.py` | Memory accounting: `resident_bytes + library + term + atom` (147–148) |

---

## References

1. Michalski, R. S. (1983). A theory and methodology of inductive learning. *Artificial Intelligence*, 20(2), 111–161. https://doi.org/10.1016/0004-3702(83)90016-4
2. Utgoff, P. E. (1986). Shift of bias for inductive concept learning. In R. S. Michalski, J. G. Carbonell, & T. M. Mitchell (Eds.), *Machine Learning: An Artificial Intelligence Approach*, Vol. II (pp. 107–148). Morgan Kaufmann.
3. Wnek, J., & Michalski, R. S. (1994). Hypothesis-driven constructive induction in AQ17-HCI: A method and experiments. *Machine Learning*, 14, 139–168. https://doi.org/10.1023/A:1022622132310
4. Kramer, S. (1995). *Predicate invention: A comprehensive view* (Technical Report ÖFAI-TR-95-32). Austrian Research Institute for Artificial Intelligence. https://www.ofai.at/papers/oefai-tr-95-32.pdf
5. Muggleton, S., & Buntine, W. (1988). Machine invention of first-order predicates by inverting resolution. In *Proceedings of the Fifth International Conference on Machine Learning* (pp. 339–352). https://doi.org/10.1016/B978-0-934613-64-4.50040-2
6. Stahl, I. (1993). Predicate invention in ILP — an overview. In *Machine Learning: ECML-93* (Lecture Notes in Computer Science). https://doi.org/10.1007/3-540-56602-3_144
7. Muggleton, S. H., Lin, D., & Tamaddoni-Nezhad, A. (2015). Meta-interpretive learning of higher-order dyadic Datalog: Predicate invention revisited. *Machine Learning*, 100(1), 49–73. https://doi.org/10.1007/s10994-014-5471-y
8. Cropper, A., & Morel, R. (2021a). Learning programs by learning from failures. *Machine Learning*, 110(4), 801–856. https://doi.org/10.1007/s10994-020-05934-z
9. Cropper, A., & Morel, R. (2021b). *Predicate invention by learning from failures*. arXiv:2104.14426. https://arxiv.org/abs/2104.14426
10. Cropper, A., & Dumančić, S. (2022). Inductive logic programming at 30: A new introduction. *Journal of Artificial Intelligence Research*, 74, 765–850. https://doi.org/10.1613/jair.1.13507
11. Ellis, K., Wong, C., Nye, M., Sablé-Meyer, M., Morales, L., Hewitt, L., Cary, L., Solar-Lezama, A., & Tenenbaum, J. B. (2021). DreamCoder: Bootstrapping inductive program synthesis with wake-sleep library learning. In *Proceedings of PLDI 2021*. https://doi.org/10.1145/3453483.3454080
12. Bowers, M., Olausson, T. X., Wong, L., Grand, G., Tenenbaum, J. B., Ellis, K., & Solar-Lezama, A. (2023). Top-down synthesis for library learning. *Proceedings of the ACM on Programming Languages*, 7(POPL), Article 41. https://doi.org/10.1145/3571234
13. Mitchell, T. M., Keller, R. M., & Kedar-Cabelli, S. T. (1986). Explanation-based generalization: A unifying view. *Machine Learning*, 1, 47–80. https://doi.org/10.1007/BF00116250
14. Ourston, D., & Mooney, R. J. (1994). Theory refinement combining analytical and empirical methods. *Artificial Intelligence*, 66, 273–309. https://doi.org/10.1016/0004-3702(94)90028-0
15. Rissanen, J. (1978). Modeling by shortest data description. *Automatica*, 14(5), 465–471. https://doi.org/10.1016/0005-1098(78)90005-5
16. Muggleton, S. (1995). Inverse entailment and Progol. *New Generation Computing*, 13, 245–286. https://doi.org/10.1007/BF03037227
17. Boden, M. A. (2004). *The Creative Mind: Myths and Mechanisms* (2nd ed.). Routledge. https://doi.org/10.4324/9780203508527
18. Clarke, E. M., Grumberg, O., Jha, S., Lu, Y., & Veith, H. (2000). Counterexample-guided abstraction refinement. In *Computer Aided Verification (CAV 2000)* (LNCS 1855, pp. 154–169). https://doi.org/10.1007/10722167_15
19. Hammond, K. J. (1986). CHEF: A model of case-based planning. In *Proceedings of AAAI-86* (pp. 267–271). https://aaai.org/Papers/AAAI/1986/AAAI86-044.pdf
20. Sutton, R. S. (1994). *Constructive induction needs a methodology based on continuing learning* (ICML-94 workshop talk). http://incompleteideas.net/Talks/ICML94-CIworkshop.html
