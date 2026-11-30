# How the fresh worlds were written, and what was exposed

Written before the run. Four separate agents (the same model family as the implementation session)
were each given `AUTHOR_BRIEF.md` word for word, with two file names. The implementation session
has not opened any world file.

| Files | Reported | Eligibility record |
|---|---|---|
| p1, p2 | not eligible | `tasks` false; everything else true |
| p3, p4 | not eligible | `tasks` false; everything else true |
| p5, p6 | eligible | eligible |
| p7, p8 | eligible | eligible |

All four failures are the same check (too few tasks in which the lock order matters and can be
obeyed). The check is the code Stage XVII used, which passed seven of eight worlds then. With four
usable sets (the registered minimum) fallback F1 does not apply, so no world was replaced.

## Exposures

1. **The author of p3 and p4 saw part of p7's world code**, when it listed running processes and
   another author's command carried it (one listing; 12 lines that look like world code). It never
   opened or changed p7. p3 and p4 are not eligible and are not used. p7 was written by its own
   author, who could not be influenced by being seen.
2. The same listing hazard means p3 and p4 text, passed on a command line, could have been read by
   anyone listing processes. No other author's listing named another author's file.
3. **The author of p7 and p8 saw a few lines of the eligibility check's code** in a traceback after
   one of its drafts crashed the check, with paths under `stage17/` and `stage18/`. It says it opened
   no such file. It reached eligibility by revising and rerunning the check several times, which the
   brief allows; the check reports pass or fail by criterion and runs no learner.

## Access check

Each author's transcript was scanned by a script that prints only tool names, file paths, module
names and times. Each opened `stage11/env.py`, its own two files, its own background-task outputs
and its own scratch scripts. None named another repository file, imported a project module or looked
at git history. The scratch folder is shared with the implementation session; no author touched
another's file or the session's.

## What this means for the evidence

The four worlds that count were written by two authors. The worlds that count were not seen by the
implementation session. The authors are the same model family as the implementer, as in earlier
stages. The four lifetime sets are the four rotations of the same four worlds, so the run covers
four fresh worlds, not eight.
