# Stage VIII: what went wrong with the adaptation gate

Written by the auditing session on 2026-11-28 after reading `HANDOFF.md`, `AMENDMENT.md`, `REPORT.md`,
`selection.json`, `learner.py`, `study.py` and `development/development.json`.
This file is a diagnosis only. No code, results or gates were changed, and nothing was rerun.

**The result stands: Baby is not promoted. G5 failed under the gate that was frozen before the run.**

## Short version

The owner's reading is correct. Baby learns one thing across boards: how often rules are small (two-state)
versus large (three-state). The selected setting, discount 1.0, means she never forgets. After 200 large boards
she can never again be confident that boards are small, so she loses her shortcut for the rest of her life.
The adaptation gate then asked her to get the shortcut back.

Two of the three causes are errors in the handoff written by the auditing session, not in the implementation.

## The three causes

**1. The handoff put "never forget" on the menu and wrote a selection rule that rewarded it.**
The handoff allowed discount 1.0 or 0.98 and said to pick the cheapest setting with no failed development boards.
That rule never looks at recovery. Never forgetting is always cheaper on a stable world, so the rule leaned
toward the one option that cannot pass G5.

**2. The amended rule broke a tie in favour of never forgetting.**
No setting had zero failures, so the rule became "fewest failures, then cheapest". At threshold 0.999 both
discounts had one failure. Discount 1.0 was cheaper (46.37 against 49.82), so it won. The effect on G5 was not
raised at that point. `REPORT.md` says this itself.

**3. G5 was unpassable as written, for any learner.**
G5 compares Baby's cost on boards 450–599 of the `shift` lifetime with her late cost in the pure `binary` lifetime
(25.6). That target is what she achieves after 300 to 600 small boards in a row with no interruption. In the
`shift` lifetime she has had at most 200 small boards since the large ones ended.

| Hypothetical learner after the shift back | Expected cost, boards 450–599 | Ratio to 25.6 | G5 (needs 0.95–1.05) |
|---|---:|---:|---|
| Never forgets (what ran) | 61.9 | 2.42 | fail |
| Forgets everything at board 400 and relearns from zero | about 35.4 | about 1.38 | fail |
| Instantly restores exactly what she knew at board 199 | about 32 | about 1.25 | fail |

The second row uses her own `binary` learning curve for boards 50–199 (39.5, 34.3, 32.3). The third uses her
cost just before the shift (32.3). These are estimates read off the formal curves, not new runs.

So even a perfect adapter fails. The auditing session criticised Stage IV–VII for an unreachable gate and then
wrote one.

## Would discount 0.98 have passed?

Almost certainly not. With discount 0.98 the count for small boards can never exceed about 51, so her
three-state probability never drops below about 1 in 53 (0.019). `REPORT.md` shows that at 0.01–0.02 a small board
costs about 39. Development agrees: at threshold 0.999 and discount 0.98 her mean cost over whole `binary`
lifetimes was 43.8, against 30.7 with discount 1.0. That is a ratio of roughly 1.5 against the G5 target.
This setting was not run formally, so this is an inference from development data.

## The underlying design problem

One counter with one forgetting rate ties two things to the same knob:

- **Depth of confidence.** The big saving needs her three-state probability under about 0.005, which takes
  200 or more remembered small boards.
- **Speed of adaptation.** Recovering within 50 boards needs a memory of about 50 boards or fewer.

No single discount gives both. This is a property of the mechanism the handoff specified, not a bug in the code.

## What Stage VIII did establish

These passed under the frozen gates and are worth keeping:

- **Learning across boards is real.** With learning switched off (`blank`) she costs the same as the control on
  small boards (61.6 against 62.2). With learning on she falls from 49.7 to 24.4 over a lifetime.
- **She learned the right thing.** Her final three-state probability was within 0.0033 of the true share in
  every lifetime.
- **She stays safe where the shortcut is unsafe.** No failures and control-level cost in `ternary` lifetimes.
- **Reliability.** 4 failed boards in 24,000 runs (12,000 distinct boards), against 543 for frozen Stage V.
- **All four failures came within 15 boards of the world changing.** A learned shortcut is exposed at a change.

Two cautions:

- What she learns is three numbers. It is the first real cross-board learning in the project, but it is thin.
- In `mixed` worlds the saving is 0.2%. The benefit exists only when the world is almost entirely small boards.

## What was and was not checked for this file

- Read: the learner, the study driver, the report, the amendment and the development table. The learner matches
  the handoff, and G5 is computed the way the handoff specified.
- Not done: no rerun of development or formal, and no independent recomputation from the raw result files.
  The report's numbers are taken as written.

## Options for a next stage (nothing here has been done)

Any of these needs a new stage with fresh seeds and gates frozen before the run. Stage VIII's result should not
be re-scored.

1. **Correct G5 to mean "regains what she had".** Compare boards 450–599 with her own cost just before the shift
   (boards 150–199), not with an uninterrupted lifetime. On the formal curves this still fails the never-forget
   learner (61.9 against 32.3) and is close to borderline for a plain reset (about 35.4), so it remains a real test.
2. **Replace the forgetting rate with change detection.** Keep the long-run counts, and add a short window of
   recent boards. When the recent boards are very unlikely under the long-run belief, switch to the recent
   evidence. Thirty small boards in a row are about 170,000 to 1 against a belief of one-third large boards, so a
   return to an easy world would be detected quickly.
3. **Remember past worlds instead of overwriting them.** Store the counts for each regime she has lived through
   and re-enter a stored one when recent boards match it. This is the only option above that could restore her
   full pre-shift confidence quickly, and it is closer to what "development" should mean.
4. **Make recovery part of selection.** Whatever is tuned in development must be scored on recovery as well as
   cost and failures, so the rule cannot select a learner that cannot adapt.

Option 1 changes a gate after seeing a result. It is a correction of a specification error, and the table above
shows why, but it should be recorded as exactly that and approved by the owner before any further run.
