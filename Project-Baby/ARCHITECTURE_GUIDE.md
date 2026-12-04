# How Project Baby works

This guide describes the Stage XVIII-c B′ development candidate, not a general-purpose AI or a formal promotion. Earlier stages use different learners. For the precise mechanism and evidence, read the [B′ report](stage18c/final/REPORT.md) and [implementation](stage18c/final/learner.py).

## Learning from interaction

**Symbolic learning** means updating explicit, inspectable records of rules and evidence. Baby receives structured observations and goals in small worlds, tries available actions, observes progress or failure, and updates those records. The action and observation language is supplied by the experiment. She does not automatically invent every possible kind of rule.

**Hypotheses** are possible explanations. **Established rules** are entries that have met the learner's evidence requirements. A working view can also contain unverified experience, so an action may rely on a tentative idea even when established knowledge is kept separately. Established status is a property of the procedure, not a guarantee of truth. [Diagnosis](stage18c/final/DIAGNOSIS.md).

**Contextual memory** means keeping information about different environments in separate collections—like keeping different notebooks for different classrooms. Baby compares current experiences with memories to select one. Similar classrooms can look alike, so she can select the wrong notebook.

**Experience routing** means deciding which notebook receives a new observation. A temporary search and a side copy help when Baby suspects a change. If an observation from one world is filed as though it belongs to another, **memory contamination** can follow: the wrong experience affects later beliefs or actions.

B′ addresses one such route after a false alarm. It restores the working view from before the search and files new experiences in sequence, judging each before learning it. It uses the existing settled update, including its treatment of contradictions; it does not add a new threshold or separate memory. Other routing and decision couplings remain. [Implementation and rejected alternatives](stage18c/final/REPORT.md#3-corrections-implemented-and-why).

**Recovery after rule changes** means learning that an old action no longer has the same effect and adapting; **old-rule recall** asks whether the earlier rule can be used again when it returns. The reported eight-seed comparison measures both on previously used worlds. It does not establish universal adaptation.

**Planning** means selecting a sequence of available actions to reach a goal, using the relationships currently represented. The campaign reports 360/360 planning and preservation probes, which are bounded tests rather than proof of broad planning ability.

**Developmental testing** uses predefined tasks, controls and evidence checks. A development comparison helps researchers diagnose and compare candidates; a registered formal evaluation and independent audit answer different questions. Only the owner can approve a classification change under the project process. Stage XIV supports the current Child classification; Stage XIX has not occurred.

## Symbolic systems and neural models

Baby's current learner changes explicit tables, rules and memories during interaction. A neural model instead learns by adjusting numerical weights through training. Conventional language models typically use those weights to predict text tokens; the current B′ learner does not do that, and it has no fictional neural parameter count. A small neural control exists in earlier research, and separate neural architecture proposals exist, but those are not the current symbolic learner. [Earlier recurrent control](recurrent.py) · [Research proposals](../Proposed-Architectures/ARCHITECTURE_PROPOSALS.md).

## Limits

The current working view and a memory-fit score still affect action choices together. Look-alike worlds and fast switching remain difficult, and a true rule may lie outside the supplied representation. Read the [current status](DEVELOPMENT_STATUS.md) and [limitations](stage18c/final/REPORT.md#6-weaknesses-and-reproducibility-limits) before interpreting results as broader capability.
