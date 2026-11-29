# Audit request: Project Baby, Stage XVII (planning)

Repository: `C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby` (local; do not push or
change remotes). Python: `py -3.12`, CPU only. Commits, all local: registration `ed365da`, worlds
frozen `fc053e4`, results `f498a72`.

Please audit independently. Treat the implementation session's report as claims to test, not as
findings. Do not edit existing files; write anything new under `stage17/audit/`.

**The owner asks you to decide whether Baby should be promoted from Child to Adolescent**, and to
say why. The bar written down for Adolescent is `stage14/ADOLESCENT_HANDOFF.md`: five abilities,
Stages XV to XVIII, then a Stage XIX examination on fresh worlds. As of this request Stage XVIII has
only been measured for feasibility and Stage XIX has not been run. Judge for yourself what that
means for the decision, and say what would have to be true to change your answer. The owner may
accept or overrule it.

Read: `stage17/PROTOCOL.md`, then the code (`world.py`, `tasks.py`, `learner.py`, `measure.py`,
`eligibility.py`, `study.py`), `AUTHOR_BRIEF.md`, `sealed/`, `results/final-1.json`, and only then
`REPORT.md`.

Questions worth answering:

1. **Replay.** Do your own reruns reproduce the raw rows, and does recomputing from the raw rows
   give the reported table?
2. **Leakage.** Can the learner reach any world rule except through actions and visible locks?
   Does anything in the task generators or the `look` harness hand it the answer?
3. **Task validity.** Are the dead-end, route and look tasks what the protocol says? Could a rule
   that ignores learning pass them? Is "above Child" a fair comparison, given the Child was handed
   only the sight of locks?
4. **How much is the written planner?** The protocol says planning is written and only rules are
   learned. Is that stated strongly enough, and do controls L1 and L2 support it?
5. **World selection.** Does eligibility (including the requirement that locks matter) favour the
   learner? Are the worlds really new? Authors' transcripts are in
   `C:\Users\jdman\.claude\projects\C--Users-jdman\e5987a5c-6f95-4ef8-90d5-071ae98b0efa\subagents\`
   (`agent-a872847612b13bba3` m1-m2, `agent-abd7f3c67f52ec541` m3-m4,
   `agent-a9ced2a3d3a1c793b` m5-m6, `agent-ae1b74b3655f4ed94` m7-m8).
6. **False knowledge.** Is any stored choice, prerequisite or lock fact untrue?
7. **Hidden weakness.** Do pooled figures hide failures by world or lifetime? Try harder or
   differently shaped tasks than the registered ones.
8. **Preserved abilities.** Without locks, does she behave as the Stage XVI learner did?

Stages XV, XVb and XVI (`stage15/`, `stage15b/`, `stage16/`, `stage16b/`) have not been audited
either. The promotion decision rests on them too, so include them. `stage18/FEASIBILITY.md` reports
that the current learner stores false facts when moved between worlds; please check that claim too.

Report each finding with the command or evidence behind it, and say what you did not check.
