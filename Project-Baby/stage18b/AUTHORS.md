# Authoring record, Stage XVIII-b worlds (30 November 2026, written before the run)

Twelve separate agents (the implementation session's model), one world each, started after the
registration commit `d0cdbf9`. Each was given `AUTHOR_BRIEF.md` verbatim with its file name. The
implementation session has not opened any world file.

## Eligibility (`eligibility.json`, from the rules alone)

Nine eligible: q1, q3, q5, q7, q8, q9, q10, q11, q12. Nine sets, nine different A worlds.
Rejected: q2 (traps), q4 (long chains and traps), q6 (its prerequisite or lock pairs repeat an
earlier fresh world's: overlap 1.0). No replacement was needed and none was made.

## What each transcript shows

Audited by tool names, file paths, imports written and pattern flags only; command text, file
contents and outputs were not displayed. Every author read `stage11/env.py`, its own world file and
the output of its own checks, and nothing else through the file tools; every world imports only
`random`; no command matched git, directory listing or search, process listing, another stage, or
another world's name.

## Slips and exposures

- Authors 1, 2, 4, 5, 6, 7, 9, 10, 11 and 12 each had one shell command refused by the permission
  check (an in-place edit of their own file, which would have put world code on a command line
  against the brief). Reports from 1, 5, 6, 7, 9, 10, 11, 12 and 2 say so. The commands did not run.
  Their text remains in those transcripts, which were not displayed.
- Author 2's first check ran out of memory and the traceback showed it a few lines of the check and
  related modules. It says it opened none of those files. Its world is not eligible and is not used.
- Twelve checks ran at once, which caused that crash and made authoring slow (up to 57 minutes).
- Author 4 was told to stop after about 55 minutes (bounded generation). Its world is not used.
- Authors shaped their worlds by the pass or fail result of the check, as in earlier stages; some
  ran it many times. The brief this time says what makes locks survivable.
- All authors are the same model as each other and as the implementer, so their styles are not
  independent. Distinctness is checked by pair overlap only.
