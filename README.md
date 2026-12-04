# DaveLM Research Lab · Project Baby

**FUNCTION FIRST. INTELLIGENCE NEXT. PERFECTION OVER TIME.**

Can a small system learn from experience, keep track of different situations, and use what it learned when the rules change? Project Baby explores that question in controlled, simplified worlds. Baby is a research system, not a person; the developmental names are project milestones.

**Current classification: Child**, approved by the owner after Stage XIV. Stage XVIII-c has a completed **development candidate**, called B′, but no registered formal examination or owner-approved promotion. Stage XIX, the proposed Adolescent examination, remains outstanding. Earlier formal failures remain failures.

[Current status](Project-Baby/DEVELOPMENT_STATUS.md) · [How Baby works](Project-Baby/ARCHITECTURE_GUIDE.md) · [Evidence and navigation](Project-Baby/README.md) · [B′ campaign report](Project-Baby/stage18c/final/REPORT.md) · [Child promotion](Project-Baby/stage14/PROMOTION.md)

## Start here

| If you want to understand… | Go here |
| --- | --- |
| The latest candidate and what the numbers mean | [Development status](Project-Baby/DEVELOPMENT_STATUS.md) and [B′ report](Project-Baby/stage18c/final/REPORT.md) |
| The actual learning machinery in plain English | [Architecture guide](Project-Baby/ARCHITECTURE_GUIDE.md) |
| Source code, stages, audits, results and reproduction | [Project Baby navigation](Project-Baby/README.md) |
| Original ideas and scientific reviews | [Phase I synthesis](Final-Reports/MASTER_RESEARCH_REPORT.md), [Phase II research](Phase-II/MASTER_RESEARCH_REPORT.md), [proposals](Proposed-Architectures/ARCHITECTURE_PROPOSALS.md) and [reviews](Scientific-Reviews/) |
| Sources and historical research | [Bibliography](Sources/SOURCE_BIBLIOGRAPHY.md) and [research folders](Research/) |

The repository root is the lab; [Project-Baby](Project-Baby/) is the experimental workspace inside it. Existing stages and evidence remain in place so their paths and history stay meaningful.

## What Baby actually is

The current development learner is a **symbolic system**: it records explicit evidence, possible rules, choices and memories that code can inspect. In a small text world, it tries actions, observes what happened and updates these structures. The world supplies a defined set of actions and observations; Baby does not invent an unlimited language of rules or see the evaluator's hidden answers.

This is different from a conventional language model, which usually learns by adjusting numerical weights to predict tokens during neural training. Baby's current interaction learning updates explicit structures, not a neural model's weights. There is no meaningful neural parameter count for this symbolic learner. Earlier experiments include neural controls, and separate proposals discuss neural models; neither makes the current B′ learner a language model. See the [architecture guide](Project-Baby/ARCHITECTURE_GUIDE.md).

The following are **conceptual diagrams**, simplified to explain behavior; arrows are not a literal call graph. They describe the development system and its limits, not a promise of general intelligence.

### Learning from an experience

```mermaid
flowchart LR
    O[Observation] --> H[Possible explanations]
    H --> A[Action]
    A --> C[Consequence]
    C --> E[Update evidence]
    E --> M[Context memory]
    M --> H
```

Baby observes a task, uses available ideas to choose an action, sees the result and updates what she keeps. An action can be wrong, and the available explanations may not contain the real rule.

### Combining learned relationships

```mermaid
flowchart LR
    R[Learned relationships] --> P[Plan a short action sequence]
    G[Current goal] --> P
    P --> A[Try available actions]
    A --> O[Observe progress]
```

In the tested tasks, Baby can use learned relationships to choose a sequence of supplied actions. This is a conceptual sketch of bounded planning, not a claim that she invents arbitrary skills.

### Established knowledge and tentative ideas

```mermaid
flowchart TD
    E[New experience] --> J[Judge against current view]
    J --> T[Tentative evidence]
    T -->|Enough qualifying support| K[Established rules]
    T -->|Conflict| R[Revise or reset pending evidence]
    K --> V[Working view for decisions]
    T --> V
    V --> A[Action can still be wrong]
```

Established rules meet the system's evidence requirements; tentative experience has not earned the same status. The working view can include both, so an unverified idea can still influence an action. “Established” means established under the experiment's rules, not guaranteed truth.

### B′: correcting a false alarm

```mermaid
flowchart LR
    subgraph Before
        B1[Search experiences] --> B2[Side copy already learns them]
        B2 --> B3[Check against that copy]
        B3 --> B4[Experience can certify itself]
    end
    subgraph After B′
        A1[Restore pre-search view] --> A2[Judge one experience]
        A2 --> A3[Learn that experience]
        A3 --> A4[Repeat in order]
    end
```

When a search ends in a false alarm—Baby concludes she was in the original context all along—the old special path could check experiences against a side copy that had already learned them. B′ restores the prior working view and files each experience through the ordinary check-then-learn path. Contradictions are handled by that existing path; real changes can still be learned. No new threshold or memory mechanism was added. [Diagnosis and code](Project-Baby/stage18c/final/REPORT.md#3-corrections-implemented-and-why).

### Similar worlds and context switching

```mermaid
flowchart TD
    W[Current observations] --> S[Compare remembered contexts]
    S --> M[Select a working memory]
    M --> A[Act and observe]
    A -->|Evidence suggests a change| Q[Investigate or switch]
    Q --> S
    M --> X[Similar worlds can be confused]
```

Think of contexts as notebooks for different classrooms. Baby tries to select the right notebook, but similar worlds can trigger the wrong one. Experience routing determines which notebook receives an observation; mistakes can contaminate it.

### Developmental progression

```mermaid
flowchart LR
    N[Newborn] --> I[Infant] --> T[Toddler] --> C[Child: current] --> A[Adolescent: target] --> M[Mature: target]
    classDef current fill:#d9f2df,stroke:#236c37,color:#123;
    class C current;
```

These labels are the project's own milestones, not claims about human abilities. The owner approved Child; later stages are goals, not achieved classifications. [Promotion record](Project-Baby/stage14/PROMOTION.md) · [Proposed next milestone](Project-Baby/stage14/ADOLESCENT_HANDOFF.md).

### Research family

```mermaid
flowchart TD
    L[DaveLM Research Lab] --> B[Project Baby: symbolic research]
    L --> P[Research proposals and reviews]
    C[Mangi-Core: neural research]
    D[DaveLM-Next: neural implementation]
    C -. Inspiration reported for B′ .-> B
    C -->|v2 source adapted| D
```

These are separate projects. Mangi-Core is the new name for the Core-XS neural research project; DaveLM-Next now includes an untrained implementation adapted from its v2 source. Its earlier local/global attention design remains a proposal. The B′ report calls Core-XS inspiration and says no Core-XS neural code, Dense v3 or training was used in Baby. Baby's symbolic abilities have not been shown to transfer to DaveLM-Next. [B′ report](Project-Baby/stage18c/final/REPORT.md#1-diagnosis).

## B′ development evidence

The protected candidate baseline is commit `c9bb194`; the latest prior documentation commit is `20a7ed4`. The results below are **reported development evidence on previously used worlds and seeds**, not a fresh formal exam or independent certification of B′. Earlier audits cover their own frozen implementations.

| Matched measure | Earlier V4 Pro | B′ |
| --- | ---: | ---: |
| Original-world performance losses in the look-alike panel | 3/54 | 0/54 |
| Stage XVI recovery, matched eight-seed comparison | 14 tasks | 13 tasks |
| Stage XVI old-rule recall, same comparison | 90.9% | 91.7% |
| Changed-rule return, first five affected tasks | 85.0% | 93.3% |
| Cycle12: most false established facts | 2 | 0 |
| Planning and preservation probes | 360/360 | 360/360 |

In the reported full development comparison, P0–P10 all passed; replay reported zero disagreements; a separate repeat matched 324/324 lifetimes; and 22/22 unit tests passed. These are saved campaign claims, not new runs performed for this documentation. [Full results and limits](Project-Baby/stage18c/final/REPORT.md#5-matched-baselines-and-candidate-results).

**A provenance correction matters:** a resumed experiment reused old results under the same `fix` label after the learner changed. The old three-seed 14-task figure belongs to an earlier implementation, not committed V4 Pro. The committed V4 Pro's matching three-seed result is 16; its matched eight-seed result is 14. The original records remain intact. [Provenance explanation](Project-Baby/stage18c/final/results/REPRO_NOTE.md).

## What still needs work

- In the look-alike panel, B′ acted correctly in the unfamiliar similar world about **58.8%** of the time, despite protecting the original world.
- In the rapid-switching cycle6 stress measure, success was about **67.1%**; many actions still rested on false assumptions.
- One memory-fit score and the working view remain coupled to action decisions. The correction did not redesign these parts.
- The system's supplied rule language is limited. Success in these small worlds does not establish generalization to arbitrary environments.
- Stage XVIII and XVIII-b failed their registered evaluations. The B′ development comparison does not reverse those results or grant promotion.

See [limitations in the campaign report](Project-Baby/stage18c/final/REPORT.md#6-weaknesses-and-reproducibility-limits), [Stage XVIII](Project-Baby/stage18/REPORT.md), and [Stage XVIII-b](Project-Baby/stage18b/REPORT.md).

## Reading and reproduction

Start with the [stage and evidence map](Project-Baby/README.md). Each historical stage has its own protocol, results and audits; use the revision and instructions specified there. The [B′ report's reproduction section](Project-Baby/stage18c/final/REPORT.md#reproduction) lists its commands and explains resume behavior. Some commands are substantial experiments; they are instructions for a separately authorized reproduction, not evidence that they were rerun for this documentation. Never overwrite saved results or treat previously used worlds as fresh holdouts.
