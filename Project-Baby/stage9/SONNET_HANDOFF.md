# Project Baby — Infant-to-Mature milestones and Sonnet handoff

The owner promoted Baby to Infant on 2026-11-28. Begin from the Stage IX lifetime learner frozen at `3291d94`, with the owner-approved setting in [selection.json](selection.json). [Promotion record and limitations](PROMOTION.md) · [formal report](REPORT.md) · [protocol](PROTOCOL.md) · [raw results](results).

Stage IX's remembered worlds encode distributions of rule sizes. They do not yet demonstrate memory of an environment's relationships, objects, or procedures. The report records 13 failures, including three immediately after an unannounced change. Its recovery gate used the owner's one-sided amendment. An independent audit was confirmed by the owner. A subsequent aggregate check and a reconstructed lifetime checkpoint are included with this handoff. Keep these facts visible when interpreting later work.

## First implementation target — Infant to Toddler

**Objective.** Learn reusable relationships and small action procedures from interaction, recall them in the right context, and use them to solve unfamiliar combinations. Detect both gradual and sudden changes, update the relevant knowledge, and retain knowledge that still works.

Build two small **text-only** environment families with primitive actions and public feedback. One may extend the Stage IV workbench. Another should use a different combination of resources, movable objects and conditional gates. Include at least two different object roles and tasks requiring two or three dependent effects. Give all agents the same public observations, actions and budgets. Do not provide hidden causal links, object roles, solutions, or the identity or timing of a rule change. Make the task generator record independent evidence about which outcomes are reachable.

Focus the architecture on a compact, evidence-backed contextual memory for learned relationships or procedures. Allow contexts to be uncertain. Support a failed prediction and a counterexample changing the affected relationship. Keep the existing Stage IX lifetime learner and Stage IV procedures available as baselines and preserve the Stage IX checkpoint. Select the smallest approach that can solve the tasks. Avoid building a general-purpose system before the evidence calls for one.

Register the task generator, baseline behavior, seeds, budgets, metrics and gates before the final evaluation. Use up to 12 development lifetimes and 24 disjoint final lifetimes per condition. Make each final lifetime an independent unit for intervals. Use 60 episodes per lifetime, at most 200 primitive actions per episode and 12,000 primitive actions per lifetime. Run a manageable local CPU study, with a two-hour wall-clock cap for final measurements and a separate cap for verification. Each arm gets the same opportunity and budget. Log actual actions, observations, knowledge updates and cost.

Final conditions should include stable worlds, unannounced sudden changes, gradual changes, familiar rules that disappear and return, and new layouts or novel combinations of mechanisms. Reserve mechanisms, layouts and object identifiers separately enough to distinguish transfer from memorized action sequences. Keep development and formal seeds and underlying rules disjoint where the family permits it. Report any exhausted finite rule family and repeated rules. Include a fresh unfamiliar task for which no learning is allowed during evaluation and a separate adaptation condition where learning is allowed.

### Recommended Toddler graduation gates

These are the proposed gates for Sonnet to freeze before opening final results. Do not change them after seeing those results.

- **Generalization and composition.** At least 90% overall success on frozen familiar-skill combinations and unfamiliar layouts. The lower bound of a paired or world-level 95% interval must be at least 80% for each category. At least half the successful combination tasks must show use of two separately acquired relationships or procedures, with evidence from the original acquisition.
- **Adaptation.** After sudden and gradual changes, Baby completes at least 80% of the last ten feasible episodes in each changed condition. For gradual change, evaluate over a defined final change window. Report early failures, actions to recover and any failures after apparent recovery.
- **Retention and context.** At least 85% success on held-out unaffected tasks after adaptation, and at least 85% success when a learned context returns. Compare the same held-out tasks before and after the change. Report errors caused by applying knowledge in the wrong context.
- **Honest uncertainty.** For cases where retained explanations disagree on a tested outcome, report when Baby requests evidence, acts despite uncertainty or stops. No retained rule used for a decision may contradict its own recorded supporting evidence. Test this against the actual stored rules.
- **Integrity and resources.** All results must be reproducible from recorded seeds and checkpoints, with independent checks of environment physics and reported success. Pass Stage IX regression and relevant Stage IV composition and transfer checks. Measure peak learned memory, including shared indices and retained prior knowledge, under 16 MB. Record CPU time, decision latency, action costs and failures.

Use a conventional learned action-model planner and a blank-memory control on the same cases. Report their results and what prior structure they receive. Promotion depends on the competence and integrity gates, not on outperforming them. If the gates fail, preserve the results and diagnose the failure before a bounded alternative. Do not tune on the final set.

## Later milestones

Each later stage should preregister its exact environments, seeds, budgets and independent checks after the prior stage is demonstrated. The figures below are recommended starting criteria, rather than claims about abilities Baby already has.

**Toddler to Child — compositional reasoning.** In at least three independently generated families, solve unfamiliar goals needing three to five linked effects and reuse learned relationships in a new order. Require at least 85% success overall and an 80% lower confidence bound on each held-out family. Preserve at least 85% success on previously learned tasks after a rule change. Test distractions, irrelevant objects and cases where a plausible shortcut fails.

**Child to Adolescent — longer-horizon planning and correction.** In partially observable tasks, retain task-relevant context across interruptions, plan around reversible setbacks and decide when more information is worth its cost. Require at least 85% goal completion across independent lifetimes, at least 80% in each registered challenge type, and successful recovery in at least 80% of feasible interrupted trials. Measure planning time, unnecessary actions and retained knowledge.

**Adolescent to Mature — broad, dependable autonomous learning.** Across at least four unfamiliar families, learn new relationships with bounded interaction, combine old and new knowledge, detect changes, and revise incorrect assumptions while preserving unrelated skills. Require at least 90% overall success, at least 80% on each held-out family, and independent replay of all registered gates. Include genuinely new mechanisms, gradual and sudden changes, context recurrence, misleading observations and resource constraints. Measure reliability and failures across many independent worlds, along with actual memory and computation costs.

Keep the 16 MB learned-memory ceiling until measured evidence supports a specific expansion. Keep CPU-only, local, text-based experimentation. A milestone is earned only after its registered competence gates pass and the owner approves promotion. Conventional comparisons remain diagnostic, without requiring architectural superiority.
