# What was recovered from the interrupted MiniMax attempt (30 November 2026)

MiniMax M3.1 Flash (through OpenCode, 19:19 to 21:33) wrote 16 files in `stage18c/`. Its source and
documents were no longer on disk afterwards (removed at about 21:33; nothing in its own commands
deletes them). They were rebuilt by replaying its successful write and edit calls from OpenCode's
local history. For the 10 Python files with a compiled copy left behind, every recorded source size
matches a rebuilt version; 9 match the final one (`study.py` was edited after it was last compiled).

The rebuilt files are kept unchanged in `minimax/`. **They are a record, not working code, and
their documents are not evidence**: `PROPOSAL.md`, `PROTOCOL.md` and `DEVELOPMENT.md` there were
written for earlier versions of the learner than the last one.

## Useful

- `trace_p6.py` found the false fact: `('c', 1, 0, 0, 3, 0, 2)`, true in D, false in A.
- The idea that nothing should be established while a rival law is present. The new rule is this
  idea, applied to the whole establishment step.
- The idea of a test that the fix does not pass by knowing nothing.

## Defective

- `_may_establish` refused tasks, but `_establish` then deleted them from the waiting list,
  although its documentation says they are kept. Its own test for this failed.
- It never allowed a second law into mature established knowledge, a cost its documents do not
  state.
- `PROPOSAL.md` and `DEVELOPMENT.md` describe a rule (16 comparable choices, half agreeing) that the
  final code does not contain, and quote Stage XVI results from an earlier version. The threshold
  rule would not have worked: on the failed lifetime D's law agreed with A's on 30 of 56 choices.
- `PROPOSAL.md` says the nine-set rehearsal is in `stage18c/dev/`. It never completed.
- The last run of its tests that finished had 2 failures of 5. The final learner has no completed
  test run, preservation run or rehearsal: those processes were killed.
- `study.used_sets` raised a TypeError in the version run at 21:01.

## Something to know about the computer

Twice (20:41 and 21:16) it ran commands that stopped Python processes by age and not by project.
The first stopped four; the second stopped all `python.exe` processes started before 21:10 but two.
Other projects' Python jobs running then may have been stopped.
