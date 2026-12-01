# Independent audit: Stage XVIII-b result and the Stage XVIII-c change (1 December 2026)

Auditor: a separate session, which did not write the learner, the protocol or the worlds. Nothing
existing was edited, committed or pushed. Everything of mine is in this folder. CPU only, `py -3.12`.

## Verdict

1. **Stage XVIII-b: not passed, as reported.** P6 failed as registered (one false established fact,
   1 lifetime of 54). Every other row is right. The record reproduces exactly.
2. **The mechanism in the report is right but its cause is not stated.** The failed lifetime is the
   one whose A and D choice laws agree most in the whole run. This was predictable from the worlds
   and the learner's constants, and it will recur on fresh worlds.
3. **The Stage XVIII-c rule should not be registered as it is.** It removes the false fact by
   establishing nothing: in the failed lifetime she then answers **0%** of D's questions from
   established knowledge. No registered row would see that. It also costs the changed-rule ability,
   as the implementer says.
4. **The cost looks avoidable.** A sketch that files the disputed law as a memory of its own, instead
   of discarding it, gave 0 false facts, 100% on D from established knowledge in the failed
   lifetime, and 96% against 51% on the changed-rule return test. This is one sketch with
   incomplete testing, not a recommendation to register it.
5. **My testing is incomplete.** Three runs were stopped by low memory and I did not restart them
   (listed at the end).

No promotion is requested and none is supported. Stage XIX should not be registered.

## 1. Reproduction of Stage XVIII-b

| Check | Result | Raw |
|---|---|---|
| Every logged action and question, my own physics, truth tables, transfer and twin worlds, no learner | 180,144 tasks and 358,560 questions, 0 disagreements | `out_b_replay.txt` |
| Rows recomputed with my own arithmetic | all equal to the report (P1 97.9%, strict 92.3%; P2 98.1%; P3 17.25 [12.8, 21.7] against 19.09 [14.7, 23.5], ratio 0.904; P4 100% to 98.3%; P5 0.613%; P6 1 of 54, 27 tasks; P9 0; P10 0) | same |
| Frozen learner rerun on my physics, 9 lifetimes and 4 schedules, compared with saved actions and memory used | 13 of 13 identical (6,816 tasks) | `out_b_rerun.txt` |
| Code after registration `d0cdbf9` | no learner, measure or protocol file changed before the results commit | git |
| Authors | 12 transcripts read by script. All started after registration. None named another fresh world or a project file other than `stage11/env.py`, its own world and the check. One listed its own file. `AUTHORS.md` is complete as far as I can tell | `out_b_authors.txt` |

I did not rerun all 270 runs, and I did not re-measure memory (P7).

**The replay now does what it claims.** P1 to P6, P9 and P10 are recomputed from the record; it
says itself that P7 and P8 are not covered.

## 2. Points on Stage XVIII-b

**P6, the cause.** Counted over all 128 situations, from the rules alone (`out_b_agree.txt`):

| | Share of choices kept or shared |
|---|---|
| A real rule change (h, k, p, q worlds) | 50% to 78% |
| Two different worlds | median 25%; 40% or more in 4 of 216 fresh pairs |
| Failed lifetime, A against D | **44%, the highest of the 54** (next 41%, then 34%) |

The learner is written to treat a law that keeps 40-45% or more (`APART`, `RELATED`, `KEPT`) as the
same world with a changed rule. The registered set rule only excluded pairs agreeing 50% or more.
So worlds were allowed in a band the learner was written to mistake. About 2% of world pairs fall
in it, so a 54-lifetime run should expect about one. The used development worlds had none (highest
38%), which is why the rehearsal could not show it.

The report's "what it would take" is right. Its phrase "this is not noise" is right too.

**P3 is sound.** The justification used control learners only. Leaving out any one D world it still
passes, 9 of 9 (ratios 0.89 to 0.94). She was ahead of the new learner in 49 of 54 lifetimes. The
nine D worlds are not fully independent (each world is A in one and X in another); this is small.

**P4 is now a different measurement from P1.** All 20 questions differ and no lifetime's answers
coincide. It is easy (100% to 98.3%), and it examines what she acts on, not established knowledge.
The 3 lifetimes that dropped lost unverified facts; nothing from B or C entered.

**"Established".** I found one route into it (`_establish`), as stated. The gap is in what is
examined: established knowledge alone is tested on A, B and C but **never on D**, and never after a
changed rule. A learner can pass by establishing nothing there. See section 3.

**Thresholds and tuning.** Fixed before fresh worlds. P9 and P10 on fresh worlds (0 of 54 each)
agree with development, so I see no sign the tuning flattered the result.

**Cost against the Stage XVIII learner** (97.9% against 99.5% on return) is reported fairly.

**Switching from birth** is an open weakness, correctly reported and not judged: established
knowledge alone answers 0% (every 6 tasks) and 16-24% (every 12).

## 3. The Stage XVIII-c rule

What the implementer reports about the failed lifetime reproduces on my physics
(`out_c_failed.txt`): 0 false facts, same actions. What is missing from that report:

| Failed lifetime | XVIII-b | XVIII-c | Sketch |
|---|---|---|---|
| Tasks with a false established fact | 27 | 0 | 0 |
| D's questions, as she acts | 100% | 100% | 100% |
| **D's questions, established knowledge alone** | 5% | **0%** | **100%** |
| Success in D (of 120) | 101 | 101 | 104 |
| Memories at the end | 3 | 3 | 4 |

**Is the rule too blunt? Yes, in three ways.**

1. While the dispute lasts, nothing at all is established in that memory: not the new law, not new
   facts of the old law, not prerequisites or locks.
2. Everything learned in that stay is thrown away on leaving. For a D she takes for A, that is all
   of D. For a real rule change, that is the change.
3. It passes P6 by the route the owner ruled out ("cannot pass memory protection tests merely by
   refusing to establish knowledge"). The registered examinations do not look where it happens.

It also leaves a smaller hole: a D choice for a situation A's established law has no rule for is
not a dispute, and can still be established in A's memory. I did not find a case; I did not have
the runs to look.

**Is the claim "no agreement threshold can fix it" right?** Yes. From 44% to about 55% a different
world with the same prerequisites and a real rule change cannot be told apart from what she sees.

**Can the cost be avoided honestly?** I think so, by not deciding the question at all. The sketch
(`c_branch.py`, about 40 lines, no new constant): same condition, same bar as XVIII-b's
establishment, but when the bar is met the disputed stretch becomes a memory of its own and the old
memory returns to what was established. Whether it was a changed rule or another world, the old
memory is untouched and the new law is kept.

The implementer's return test, with locks, on the q worlds (9 pairs, 4 new seeds, 36 lifetimes per
learner; `out_c_back.txt`):

| A, A's changed rule, B, changed rule again | XVIII-b | XVIII-c | Sketch |
|---|---|---|---|
| First 5 affected tasks back | 63.3% | 51.1% | **96.1%** |
| All affected tasks back | 84.8% | 82.2% | 99.1% |
| Memories holding both laws of A at some task | 23 of 36 | 0 | 0 |

The implementer's cost (63% to 53%) reproduces (63% to 51%).

**What I do not know about the sketch.** Its Stage XVI rows, its behaviour on the switching
schedules and twin, and its transfer were not measured (runs stopped). In the only near-world
lifetime finished at 73% agreement it was worse in D than the others (72% against 86% success; 25%
from established knowledge). It adds a memory per changed rule, and there are at most six. Treat it
as a direction to develop, not a result.

## 4. Where the implementer is wrong or incomplete

1. `REPORT.md` does not say the failure was the highest-agreement pair, or that the set rule (50%)
   and the learner's constants (40-45%) left a band open.
2. `stage18c/DEVELOPMENT.md` reports "established knowledge alone 95-100%, identical". That is A, B
   and C. On D it is 0%. This should be the first line of the cost.
3. "A rule change keeps about half": it keeps 50% to 78%; half is the bottom of the range.
4. The fix was built for one lifetime on worlds that are now used. Zero in one lifetime says
   nothing about the rate. At about 1 failure in 50, roughly 150 clean lifetimes are needed before
   a zero-tolerance row is a fair bet, or a test built to contain the hard case.
5. Stage XVIII-b had no examination of established knowledge for D. That is a gap in the
   registration the owner approved, not only in XVIII-c.

## 5. Plan, in order

1. **Build the hard case into development.** A D whose choices agree with A's at 40% to 75%
   (`Near` in `c_tests.py` is one way), on used worlds, many seeds. Without it nothing can be shown.
2. **Decide the design** between: discard (XVIII-c), file separately (the sketch), or something
   else. Compare on: false established facts; D from established knowledge alone; the changed-rule
   return test; Stage XVI rows; switching and twin; transfer; memory count.
3. **Close the remaining route**: a choice for a situation the old law has no rule for.
4. **Run the full comparison** on the formal lifetimes and schedules with few workers, resumable,
   then replay and verify. Memory on this machine stopped three of my runs and one of the
   implementer's.
5. **Only then** propose a registration to the owner.

**What the next registration should require** (for the owner to approve; no graduation requirement
is changed, these close gaps in how they are measured):

- Everything in Stage XVIII-b's rows, unchanged, including zero false established facts.
- **Established knowledge alone answers D** at the end of the lifetime (a threshold set on used
  worlds before fresh ones exist).
- **A near-world schedule as a row**: D agreeing 40% to 75% with A; no false established fact, and
  D answered from established knowledge alone.
- **A changed-rule return row**: rule changes, she lives elsewhere, returns; first tasks back above
  a threshold fixed in advance. Stage XVI's rows do not cover this.
- Stage XVI rows on used worlds as a preserved-ability check, reported.
- The set rule: either keep pairs up to 50% and say so, or state the band excluded as a limit.
  Do not quietly lower it to 40%; that would hide the weakness.
- At least 8 fresh worlds, one author each, as before. Enough lifetimes that a 1-in-50 fault is
  likely to appear.
- Switching from birth stays reported as an open weakness unless the owner decides otherwise.

## Not done, and why

- Near-world test: 12 of 216 runs finished (`out_c_near_partial.txt`, one lifetime per cell, an
  anecdote). Stopped for low memory.
- Stage XVI rows for the three learners (`c_more.py xvi`): stopped for low memory, nothing saved.
- Switching schedules for the three learners (`c_more.py switch`): not started.
- Full 270-run verification and memory size: not repeated; 13 runs were.
- Carried over from the last audit and still open: planning outside the one lock form, confidence
  on planning tasks, the costed look, three rule forms for J1, all J gates together.

Commands are in each script's header. `c_tests.py near` resumes from `out_c_near.jsonl`.
