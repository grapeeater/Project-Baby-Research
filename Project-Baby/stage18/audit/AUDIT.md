# Independent audit: Stage XVIII

Audit session, 2026-11-29. Branch `stage18` at `6ef8b79`. Nothing existing was edited, committed or
pushed. Everything new is in `stage18/audit/`. CPU only.

**Bottom line: the report is right. Stage XVIII did not pass, the record reproduces exactly, and the
failure is P3 as registered. The implementer understates two things: P1 and P4 are one measurement,
and the misfiling fault has two traceable causes that the registered row P6 was never able to meet.**

No promotion is requested and none is supported. Stage XIX should not be registered yet.

## What was run

| Command (from the repository root) | Output | Result |
|---|---|---|
| `py -3.12 stage18/audit/a18_replay.py` | `out_replay.txt` | Every logged action through audit physics, no learner: 0 disagreements |
| `py -3.12 stage18/audit/a18_rerun.py 7` | `out_rerun.txt`, `.json`, `.log` | All 48 `new` lifetimes rerun with the learner on audit physics: 0 differences |
| `py -3.12 stage18/audit/a18_p3.py` | `out_p3.txt` | The transfer row examined |
| `py -3.12 stage18/audit/a18_record.py` | `out_record.txt` | Smaller questions from the saved record |
| `py -3.12 stage18/audit/a18_misfile.py trace ...` / `sweep 3 7` | `out_misfile_trace_*.txt`, `out_misfile_sweep.json` | Cause of the cycling corruption |
| `py -3.12 stage18/audit/a18_kept.py xvi 3 7` / `single 2 7` | `out_kept_xvi.txt`, `out_kept_single.txt` | Earlier abilities |
| `py -3.12 stage18/audit/a18_p5.py 2 7` | `out_p5.txt` | Wrong-world actions counted action by action |
| `py -3.12 stage18/audit/a18_authors.py` | `out_authors.txt` | The four author transcripts |
| `py -3.12 -m stage18.study replay`; `py -3.12 -m unittest stage18.test_stage18` | | Same output as `results/replay.txt`; 6 tests pass |

Audit physics is `stage17/audit/audit_common.py` (own world step, lock rule, task search). The
replay and the 48-lifetime rerun were run under Python 3.13; the study ran under 3.12. They agree.

## 1. Reproduction: confirmed. The stage's replay claims a little too much

- **Learner-free replay, audit physics:** 92,160 learning tasks and 255,360 examination questions,
  0 disagreements. Every examination share recomputes. A's questions are unseen in all 48 lifetimes.
- **Learner rerun, audit physics:** all 48 `new` lifetimes match action for action, including every
  examination answer and the D curves. The D curves of the learner new to D and of `truth` also match.
- **P5 recomputed:** 400 of 119,682 actions (0.33%), as saved.
- **P6 recomputed after every task with audit tables:** 0 in kept memory; 0 anywhere at each
  visit's end. A stricter check (each memory against the one world that owns it) also gives 0.
- **Examinations change nothing stored:** a hash of everything stored, before and after every
  examination, 0 changes.
- **P3 recomputed:** her 20, `truth` 19, new learner 25; lower bound of her saving exactly 0.

Where the implementer is wrong: `PROTOCOL.md` says the replay "recomputes every row". It cannot.
P5, P6's task-by-task trace, P7 and P8 are copied from the record, because the record holds no
stored facts between tasks and no note of which memory was in use. The replay checks P1 to P4 and
the final facts. My rerun covers P5 and P6. **P7 (memory) was not re-measured by anyone.**

## 2. The two changed readings

### Persistent context: it carries only an index, and it decided one threshold

- The code hands one integer from question to question (`identified`). Each question gets a new
  frozen copy. My rerun raises an error if anything else is carried; it never did.
- What it buys: under the strict reading failed questions on return are spread over all 20
  positions (46 failures in 960). Under persistent context only the first question ever fails (4).
  She pays for working out where she is once per examination instead of every question.
- Effect on the verdict: **P1 passes under both readings** (strict 95.2%, drop 4.8 against 5).
  **P4 passes only under persistent context** (strict drop 4.8 against 3).
- It is the easier reading and was adopted after the strict one missed in development.
  `CLARIFICATION.md` says both things plainly. I have no objection to how it is documented.

### P1 and P4 are the same examination

In 48 of 48 lifetimes the examination "after B and C" and the one "on return, before practice" are
identical action for action. Nothing happens between them. **The stage has eight independent rows,
not nine.** P4 as built cannot fail when P1 passes within 3 points. The handoff wrote them as two
targets; a real P4 would ask A's questions while she is still settled in C, without letting the
questions themselves tell her she is in A.

### The transfer target: not easier in a way that matters here

- 80% of a ceiling plus a lower bound over zero is weaker than "half the tasks, lower bound over
  25%". The original is reported beside it and failed. That is as the owner approved.
- The revised rule was proposed after seeing the first fail. The protocol says so.
- It failed anyway, so nothing was gained by the change in this run.

## 3. The `truth` ceiling: fair, slightly generous to the ceiling

- It is the Stage XVII learner handed D's true prerequisite and lock rule for every pair, and no
  choices. That is more than she could carry from A, and it has no switch to notice. Both make the
  80% bar harder for her, not easier.
- It is an upper bound on what can transfer, but **not a ceiling on the measured statistic in every
  world.** In the set whose D is `p5+p8`, `truth` took 24 tasks and the new learner 21, and `truth`
  was below the new learner in 5 of 12 lifetimes. In that world the work is all in the choices, and
  knowing the rules does not help.

## 4. P3

### The verdict is applied as registered

Lower bound of her saving is 0.0000 and the rule needs it above zero. It is exactly zero under 20
other random generators too (`out_replay.txt`), so the verdict does not depend on seed 80000. The
strict reading gives the same numbers.

### The statistic is not sound enough to register again

- **One lifetime moves it.** Leaving out any one of 48 lifetimes gives her 19 or 20, `truth` 18 or
  19, the new learner 24 or 25. The "80% of `truth`" condition flips in 1 of 48.
- **It is decided by the hardest world.** By set, tasks to 90% (her / `truth` / new):
  24/24/21, 7/7/18, 27/24/28, 7/6/never. The pooled curve crosses 90% where the two hard sets do.
- **The run had four D worlds, not 48.** Development drew 48 different world sets; the run had four
  sets of 12 seeds. Resampling lifetimes treats 48 as independent and they are not.
- **Low power on this kind of data.** Resampling this run's own lifetimes, the registered rule
  passes 28% of the time at 48 lifetimes. On development curves it passed 86% to 99%.

### What I would register next time (not for this run)

A paired rule on each lifetime's own three curves:

1. Score = share of D's questions solved, averaged over D tasks 1 to 30.
2. Her gain = her score minus the new learner's, same lifetime. Same for `truth`.
3. Pass if `truth`'s gain has a 95% lower bound above zero (measurable), hers does too, and her
   mean gain is at least 80% of `truth`'s.
4. At least 8 different D worlds, the bound taken over worlds as well as seeds, and the gain
   reported per world.

Described on this run only, changing nothing: her gain 11.7 points [7.6, 15.7], `truth` 13.0
[9.5, 16.6], ratio 0.90; she was ahead in 39 lifetimes and behind in 9. Per set her gain was
1.2, 17.6, 3.4 and 24.4 points: clear in two worlds, nearly nothing in two. Under resampling this
rule would pass 93% of the time. **That is a description. `p5`-`p8` are used and this run stays failed.**

The owner should also decide whether transfer speed belongs in the Adolescent bar at all. The
measured benefit depends almost entirely on whether a world's difficulty lies in its rules or its choices.

## 5. Misfiling

### Why 12-task cycling corrupts kept memory: two causes, both traced

Both come from a search (the period when she does not know where she is) that is still open when the
world changes. Every task of a search is learned into two side memories, with no check that those
tasks came from one world.

1. **A new memory adopted from mixed tasks** (`p8 p5 p6`, seed 98002). The search opened at task 31,
   in C. Five C tasks went into the scratch memory. At task 36 the world became A; that task also went
   into the scratch, and the scratch was adopted as a new memory in the same step (`_adopt`). It held
   10 facts false for C from the single A task. Trace: `out_misfile_trace_p8_p5_p6_98002.txt`.
2. **A "false alarm" that keeps the side copy** (`p7 p8 p5`, seed 98002). In C she wrongly settled
   on A's memory, then opened a search. The memory just left keeps learning every search task "in
   case it is still this one": eight C tasks, then four A tasks. At task 39 the search ended as a
   false alarm and that side copy replaced A's memory whole (`_settle`, `left[1]`). A's memory then
   held 30 facts false for A. Trace: `out_misfile_trace_p7_p8_p5_98002.txt`.

A contributing cause in the first case: a young memory raises no doubt, so C went unnoticed for
seven tasks and the search opened late.

On new seeds (`sweep 3 7`, the four sets, seeds 990001-990003):

| Visit length | Lifetimes ending with a mixed memory |
|---|---|
| 6 tasks | **8 of 12**, with up to 6 memories for 3 worlds |
| 12 tasks | 0 of 12 (the run had 2 of 8; development 0 of 22) |
| 20 and 30 tasks | 0 of 12 |

So it is rare at 12 and common at 6. It is a design fault in those two write paths, not bad luck.

### Can P6's definition hide a mixed memory? No, but P6 is weaker than the handoff's row

- "No single visited world accounts for it" would have caught both traced cases: each mixed memory
  is false against every world. `stress.py` reported one of them as 118 false facts because it tied
  the memory to the wrong world; the real figure is 10. The corruption is real either way.
- What P6 does not cover: **facts in working notes during a visit.** In the registered run she held
  false facts in working notes in 1.2% of tasks (up to 39 at once) and acted from them. The handoff
  says "false stored knowledge, any world: zero". Reading it as "kept memory" is a third softening
  after the two the owner approved. It is disclosed in the protocol, but I did not find an owner approval for it.
- P6 passed because the registered schedule has 120-task visits. It does not show that knowledge
  stays clean when worlds change quickly, and the report says this.

## 6. Learned versus written: described honestly

- `PROTOCOL.md` states that the planner, the choice of memory, the checks and their thresholds are
  written and tuned on used worlds, and that only choices, prerequisites and locks are learned. That
  matches the code: about 27 constants in `learner.py`.
- Nothing is tuned to a named world. No world name appears in `learner.py` or `forms.py`.
- Two things the write-up should say more plainly:
  - **The design assumes worlds differ in their choices.** Constants such as "another world keeps
    about one in four" rest on eligibility rejecting sets whose choices agree on half or more. The
    twin result (7 of 8 corrupted) is the same assumption failing.
  - **The Stage XVI check was run 30 times in development** (`dev/change-1` to `-30`) while the
    constants were adjusted. It held on other seeds and worlds (section 7), so I do not think it is overfitted.

## 7. Earlier abilities: kept

| Check | Result |
|---|---|
| Inside one fresh world, against the Stage XVII learner (the run's own) | 12 of 12 identical |
| Inside one Stage XVII world with locks, new seeds (`single 2 7`) | 14 of 14 identical: every action, fact and 840 frozen answers |
| Stage XVIb lifetimes, registered worlds and seeds, every third (112) | below |

| Stage XVI row | Stage XVI learner, same 112 | Stage XVIII learner |
|---|---|---|
| First 30 after a change (at least 75%) | 84.9% | 86.2% |
| Tasks to 90% (at most 15) | 15 | 14 |
| Late (at least 95%) | 99.8% | 99.8% |
| Known law returns (at least 85%) | 92.6% | 92.3% |
| Unaffected probes (at least 95%) | 100% | 100% |
| False stored facts | 0 | 0 |

One cost: in **20 of 112** lifetimes a changed law was taken for a new world (a second memory
was made). The rows still hold, and the development note gave 7 of 48. The same margin of one task
on the "tasks to 90%" row remains.

## 8. World authoring

The exposures in `AUTHORS.md` are complete as far as cross-author sight goes, and none affects `p5`-`p8`.

- Each prompt is the brief verbatim, with the two file names filled in.
- Only the `p3`/`p4` author ever saw another world's name or code (`p7`, in one process listing).
  `p3` and `p4` are not used. No result shown to any author contained overlap numbers or learner code.
- The `p7`/`p8` author saw three project file names in a traceback (`stage17/env.py`,
  `stage17/tasks.py`, `stage18/eligibility.py`). As disclosed.

Not in `AUTHORS.md`, and minor:

- The `p5`/`p6` author wrote a script that swapped rule variants in and out and reran the check (6
  runs). The `p7`/`p8` author ran 22 checks and its own density script. As in Stage XVII, the worlds
  were shaped by the pass or fail check.
- The `p7`/`p8` author also listed running Python processes. The listing held no other author's file.
- Authors started 34 seconds after the registration commit. The learner did not change after it.

What it means for the evidence: four worlds from two authors, all of the one rule template, and `p7`
and `p8` are near twins in form. Half the worlds failed the `tasks` check because the brief gives no
guidance on how many pairs a lock should cover.

## 9. Before Stage XIX could be registered

1. **Stage XVIII has to pass.** With a transfer row that is sound (section 4), or an owner decision
   that transfer speed is not part of the bar.
2. **Close the two misfiling paths** (section 5) and register a row with short visits. Nothing learned
   during a search should be kept unless the search's tasks are shown to be one world.
3. **Decide the twin case in writing:** fix it, or state that persistence is only claimed for worlds
   with different choices.
4. **Replace P4** with a measurement that is not P1.
5. **Get an owner ruling on working notes** under "zero false stored knowledge".
6. **More and more varied worlds:** at least 8 usable, more than one template, authors given lock
   density guidance, world text never passed on a command line.
7. **A record that can be replayed fully:** which memory each action came from, and stored facts (or
   their hash) after each task.
8. **Carried over from the last audit and still open:** planning outside the one lock form (her
   development figures on other shapes leave wrong beliefs, a risk for J5), stated confidence on
   planning tasks, a look that costs something, J1's three rule forms.
9. **Feasibility of all nine J gates together** on used worlds with the final learner, before
   anything fresh is written.

## The pass/fail record sent with this request

I checked the implementer's summary of Stages VIII to XVIII against each `REPORT.md`. It is
accurate. Stages XV to XVII match my previous audit.

## Not checked

- P7, peak memory (11,705,966 bytes reported).
- P8 beyond my own full rerun of the `new` arm. The `previous` arm and the non-D visits of `wiped`
  were replayed without a learner but not rerun with one.
- The reported stress schedules were not rerun as saved, except the two cycling lifetimes traced.
  The twin result was not rerun.
- Development claims (`DEVELOPMENT.md`, `dev/`), except that the transfer curves were read for section 4.
- The new-rule-shape results in `DEVELOPMENT.md`.
- The learner was read, not verified line by line. Trust rests on reruns against audit physics.
- Extra runs use 2 to 3 seeds per set and are indications, not registered evidence.
