# Stage XI independent audit

Auditor: Fable agent, 2026-11-28. I did not build this experiment. Everything below was recomputed
from the 864 raw records and 216 checkpoints in `stage11/results/` with code in this folder. I did
not use `study.summarize`, did not call `verify.main()` or `study final`, and changed nothing
outside `stage11/audit/`.

**Bottom line: Child is not earned. C1, C3 and C7 fail, as the report says; the registered C5 also
fails, and the C2, C4 and amended-C5 passes are weaker than the report's table suggests.**

## Gate verdicts

Intervals are my own bootstrap over the 24 lifetimes (10,000 draws, seed 80000). Every number in
`results/summary.json` that I recomputed matched.

| Gate | Verdict | My numbers |
|---|---|---|
| C1 Composition | **CONFIRMED FAIL** | Pooled 77.95% of 2,880 probes (needs 85%). `alpha` and `beta` 100% in all four cells. `sealed` `compose` 33.5% [28.8, 38.3], `trap` 34.2% [29.6, 39.0] (lower bound needs 80%) |
| C2 Retention | **CONFIRMED PASS** as registered | `unaffected` after the change: `alpha` 100%, `beta` 99.8%, `sealed` 86.7% [83.1, 90.0]. The gate asks only for the mean. See finding 3: in `sealed` this is not a retention result |
| C3 Unfamiliar rules | **CONFIRMED FAIL** | `sealed` 33.5% and 34.2%, as C1 |
| C4 Conflicting memories | **CONFIRMED PASS** as registered | A success in the first 3 episodes after 144/144, 144/144 and 137/144 (95.1%) later switches. 13,297 conflicts logged (13,213 in training, 84 in probes). See finding 2: the `sealed` pass comes from tasks the change does not touch |
| C5 as registered (belief against `ablated`) | **CONFIRMED FAIL** | `baby` 7.26 failed episodes, `ablated` 7.18. Difference -0.08 [-0.46, 0.19]. Needs a positive lower bound and 10% more |
| C5 as amended | **CONFIRMED PASS** as coded | C5a: `conventional` 14.68 against 7.26, difference 7.42 [6.19, 8.69]. C5b: memory changed at 100%, 88.9%, 97.9% of switches. C5c: reuse 96.5%, 96.1%, 95.0%. See finding 1: C5c passes only because of the learner change made after it failed |
| C6 Validity | **CONFIRMED PASS** | `blank` 0% in all six `compose`/`trap` cells; 21.0%, 14.4%, 16.5% on `unaffected` after. See finding 7: this could hardly have come out otherwise |
| C7 Integrity | **CONFIRMED FAIL** | 321 false stored choice rules for `baby`, all in `sealed` (1,785 over the four arms: 321, 321, 330, 813). No false prerequisite fact in any arm. Other parts pass: see below |

C7 parts, each checked separately:

- **Replay.** My own physics replayed 1,605,726 logged actions in 169,920 tasks: no outcome, `solved`,
  `shortest` or `success` differed. Law schedules match the protocol table. All four arms saw
  identical tasks in every lifetime.
- **Reproduction.** I reran all 864 lifetimes with the frozen learner on my physics, handing it a
  scene object with no family inside. Every training log and all 23,040 probe episodes came out
  identical, and the 216 saved checkpoints equal the rerun learners' state.
- **Probe novelty.** 0 of 11,520 `compose`/`trap` probe rows had a needed set seen in training. All
  have depth 3-5 (168/168/144 per family and kind), two other targets, and every `trap` has a
  look-alike.
- **Tests.** Stage IX (11), Stage X (7) and Stage XI (8) tests pass today. I cannot show they were
  run before the freeze.
- **Memory.** Recorded peak 1,401,561 bytes. Almost all of it is the fixed table of 2,451
  hypotheses; the largest pickled learner is 11 KB. Well under 16,000,000.
- **Final run issued once.** See "Was the final run issued once" below.

Where code differs from wording, none of it changes an outcome:

- C1 "pooled" is the mean of six cell means. With 480 probes per cell that equals the pooled rate.
- C6 in code also covers `unaffected` after the change. It passes either way.
- C5b/C5c count a memory change from the context index at the end of each 10-episode block and from
  new-memory counts. An in-place rewrite of a memory is not counted as a new one.
- C7's check covers rules newly written, not rules copied into a new memory (finding 9).

## Findings, by severity

### 1. High: amended C5 passes only through a learner change made after it failed

- The registered C5 fails on the final data as it did in development. The belief adds nothing in any
  family (`ablated` minus `baby`: +0.04, +0.25, -0.54 failed episodes).
- The amendment replaced the failing comparison with one already known to pass (`conventional`;
  AMENDMENT.md says so) and added C5b and C5c. C5c then failed in development and `learner.py` was
  changed (12 lines, the only learner change between `f507971` and `57ec89c`).
- I ran the pre-change learner (`f507971`) on the same final `alternate` lifetimes. Reuse would have
  been **83.9% (`alpha`), 87.2% (`beta`), 91.5% (`sealed`)**: C5c fails without the change. Other
  measures barely move (failed episodes 2.21, 1.25, 19.0; switch recovery 100%, 100%, 94.4%).
- The change lets her return to any other memory that differs somewhere, without that memory having
  predicted the outcome. It reverses rule 3 of DEVELOPMENT.md ("a context switch needs a memory that
  positively predicted the outcome") and is safe only because these worlds have exactly two laws.
- What the amendment weakened: the Stage IX belief is no longer tested at all. What it added: C5b and
  C5c are real measurements of reuse, but tuned on development before the final run.
- C5a is carried by `alpha` and `beta` (+12.1, +6.2). In `sealed` it is +4.0 [2.7, 5.2], on a base of
  18.6 failures in 60 episodes.
- AMENDMENT.md discloses the order of events honestly. It gives post-change `beta` reuse as 93.1%;
  I get 98.5% (93.1% is the share of switches where memory changed). The other development figures
  reproduce: 1.42 against 1.46, 88.9% and 87.9% before, 94.4% after, new memories 64 to 53.
- Reproduce: `rerun.py prefix`, `rerun.py devfrozen`, then `analyse_reruns.py`.

### 2. High: the C4 pass in `sealed` does not show recovery from a switch

- A switch counts as recovered if any of the next three episodes succeeds. Many episodes use only
  targets whose right choice is the same under both laws, and succeed with no adaptation.
- In `sealed`, 102 of the 137 recovered switches had successes only on such untouched tasks. Counting
  only tasks the change touches, 35 of 119 switches (29.4%) show a success within three episodes
  (`alpha` 95.7%, `beta` 99.0%).
- `sealed` success on touched tasks is 21.8% in the first three episodes of a block and 64.0% in the
  rest. `alpha`: 92.3% and 95.9%.
- `conventional`, which has no second memory, also passes C4 as written: 95.8%, 100%, 95.1%. The gate
  does not separate remembering from relearning.
- Reproduce: `gates_from_records.py` (`C4`), `supplement.py` (`alternate_success_by_position`).

### 3. Medium: the C2 pass in `sealed` is not evidence of retention

- The same 20 tasks scored 76.0% before the change and 86.7% after. She was still learning
  prerequisite pairs; nothing was at its ceiling to be retained. The report states the two numbers
  but still lists C2 as a plain pass.
- By depth after the change: one target 100% (204 probes), two 79.5% (161), three 73.0% (115). The
  mean clears 85% because 42% of the probes need no prerequisite.
- The interval's lower bound is 83.1%. The gate has no bound, so this does not change the verdict.
- 41-44% of these probes had a needed set already met in training. The protocol does not claim
  otherwise.

### 4. Medium: the false rules had effects the report does not mention

- In `sealed` **stable** worlds, where nothing changes, `baby` made 49 revisions, created 2 new
  memories and logged 125 conflicts. `alpha` and `beta` stable worlds have none of these.
- 12 choice entries that are wrong under both laws were still stored at the end of `baby` lifetimes.
- The 321 are 107 events counted three times: all occur in episodes 0-29, which are identical in the
  three conditions.

### 5. Medium: the report's explanation of the failure holds, and understates its reach

Confirmed:

- The true prerequisite rule is in the learner's language for 24/24 `alpha` and `beta` seeds and 0/24
  `sealed` seeds. No hypothesis even covers all true `sealed` pairs.
- All 72 `sealed` `baby` lifetimes end with no hypothesis left. The last one dies by episode 8
  (median episode 2).
- At the end of `sealed` stable lifetimes 55.1% of true pairs are proven, with no false ones. Choice
  accuracy is 99.9%.
- Probes where every needed pair was already proven: 223 of 223 succeed. Probes with an unproven
  pair: 13.8% of 737. All 635 failed `sealed` probes contain an attempt on a blocked target; 2
  contain a wrong choice on an unblocked one.
- All 321 false rules were written after a failed action while wrong hypotheses were still alive;
  318 of those actions were on a blocked target. I did not trace the other 3.

Omitted or loose:

- She also fails ordinary `sealed` training tasks: 74.7% in the last 30 stable episodes, 47.9% at
  depth three. The shortfall is not confined to unfamiliar compositions.
- "Within her feature language" is true of law A. Law B's exception depends on the third attribute,
  so only the full-tuple table can hold it: that part is memorised entry by entry.
- In `alpha` and `beta` she proves about 2% of pairs and gets the rest from the one surviving
  hypothesis. Those 100% scores show selection of a form supplied by the same author, as the report
  admits.

### 6. Medium: the order is as claimed in git, but the claims around it cannot be verified

- Commits: `3ce124b` 12:43:49 (protocol, `env.py`), `f507971` 12:48:37 (learner, families, sealed
  family, development log), `57ec89c` 12:53:37 (amendment, learner change, verifier, tests). The
  reflog agrees. `summary.json` names `57ec89c`; `results/` was created 12:53:42.
- `PROTOCOL.md` is byte-identical to `3ce124b` and `sealed/family.py` to `f507971` (blob hashes
  `72e233a1`, `7833dc62`). No tracked file is modified. `DEVELOPMENT.md`, `env.py` and `families.py`
  are also unchanged since their commits.
- `learner.py` was created 74 seconds after the registration commit and `study.py` at 12:46:37, two
  minutes before the commit that reports three rounds of learner changes and a 288-lifetime
  development run. That is possible for an automated session but leaves no margin. Git cannot show
  that no learner existed before registration.
- `sealed/family.py` sat in the implementer's working tree from 12:44:10 and was committed by that
  session together with the learner. "Written by a separate agent" and "not read" rest on its word.
  One supporting fact: its compiled cache file was first created at 12:54:42, during the final run.
- Development seeds were used only with `alpha` and `beta` in the code as committed.

### 7. Low: C6 cannot fail on `compose` and `trap`

In probes the `blank` arm is erased and frozen, so it cannot learn even within the episode, and the
budget allows two mistakes across 6-10 required actions. 0% is guaranteed. It shows nothing about
whether the tasks need what `baby` learned in training.

### 8. Low: probe novelty is at the level of the needed set only

98-99% of needed targets and 62-69% of needed prerequisite pairs in the probes had already been
needed in training. The set check is implemented as registered and holds.

### 9. Low: copied rules are outside the false-rule check

A new memory starts as a copy of the old one. Copied entries that are wrong for the new world are not
counted by `study.py` or `verify.py`. At the end of `baby` lifetimes I count 146 (`alpha`), 71
(`beta`) and 147 (`sealed`) entries wrong under the law that best matches their memory, out of about
15,500 each. Under a strict reading of "every stored rule" `alpha` and `beta` would not be at zero.
The learner treats these as guesses and corrects them in place.

### 10. Low: smaller points

- `trap` scores match `compose` in every family. It adds a look-alike, not a shortcut that fails.
- `verify.py` has its own physics but takes task generation and the law schedule from `study.py`. My
  schedule check was written from the protocol table and agrees.
- Peak memory is sampled every tenth episode.
- The two harness fallbacks never fired in the final run: no training scene was redrawn and every
  probe has depth 3 + index mod 3.
- `sealed` meets the interface checks on all final seeds (prerequisite density 4.0%, change alters
  25% of choices).

### No leakage or unfairness found

- `learner.py` imports only `itertools`. It receives targets, goals, dial positions and whether an
  action advanced. It reproduces every log when given a scene with no family attached.
- It never receives the family name, seed, law flag or probe answers. Frozen probe copies are fresh
  for each probe.
- Built-in knowledge is disclosed in its docstring: the interface, and that a change leaves
  prerequisites alone.
- Arms: same tasks, same budgets, same code paths apart from the stated differences.

## Was the final run issued once

**Supported by everything I can see; not provable.** The report does record the question, as C7
requires.

From the files alone:

- `study final` refuses to run if `results/` exists. `results/` was created at 12:53:42, five
  seconds after the freeze commit, and `summary.json` reports 107 seconds, ending 12:55:29.
- All result files were written between 12:55:13 and 12:55:29 (`verify.json` at 12:57:12).
- A deleted and repeated run would leave the same traces.

From the implementation session's command log, which I opened **only for this question and only after
the verdicts above were written**:

- I scanned it for commands containing `stage11.study`, `study final` or `stage11/results`
  (`logscan.py`). There were 10 matches.
- Exactly one issues the final run: 12:53:39, `py -3.12 -m stage11.study final` followed by
  `stage11.verify`. No matching command deletes or recreates `results/`.
- The scan printed the first 260 characters of each match, so I also saw the start of some learner
  edits and one development run. I used none of that for any verdict.
- A keyword scan cannot exclude a final-seed run made some other way, for example from a scratch
  script. I did not read the log further to look for one.

## Not checked

- Whether the sealed family's author saw the learner, or the implementer saw the sealed family,
  before the freeze.
- Whether any learner or development work predates the registration commit.
- Whether the Stage IX and X tests were run before the freeze (they pass now).
- The 3 false rules written on unblocked targets, individually.
- `resident_bytes` line by line; I relied on the pickled size and the size of the hypothesis table.
- Timing and CPU figures.
- Stage IX and X results themselves.

## Files

- `audit_common.py`: my physics, scoring and bootstrap.
- `gates_from_records.py` -> `out_gates.json`: gates from raw records.
- `rerun.py frozen | prefix | devfrozen` -> `out_rerun_*.json`: lifetimes rerun on my physics.
- `analyse_reruns.py` -> `out_rerun_analysis.json`. `supplement.py` -> `out_supplement.json`.
- `learner_f507971.py`: the committed pre-change learner, extracted with `git show` (blob `52f7d6a4`).
- `logscan.py <session log>`: the keyword scan described above.

Run each from `Project-Baby` as `py -3.12 stage11/audit/<script>`.
