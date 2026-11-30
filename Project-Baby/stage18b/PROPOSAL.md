# Stage XVIII-b: proposed protocol (awaiting the owner's approval)

30 November 2026. **Nothing here is registered. No fresh world exists.** Everything below was
developed and measured on used worlds only. Stage XIX is not started and no promotion is requested.

## What stands unchanged

- Stage XVIII **failed** (transfer row; her saving's lower bound was exactly zero). The handoff's
  original transfer target also failed (20 tasks against 25). Neither is re-judged by this proposal.
- Stage XVIII's code, record and worlds are untouched. The new work is in `stage18b/`.
- The audit of Stage XVIII is committed as written (`stage18/audit/`).

## The owner's decisions (30 November 2026, verbatim)

1. "Distinguish temporary hypotheses from verified knowledge. Report incorrect assumptions and their
   consequences separately. Do not allow unverified information to become established knowledge
   without sufficient evidence."
2. "Keep knowledge transfer as an Adolescent requirement. Correct the unreliable statistical
   measurement, justify the replacement independently of whether Baby passes, and require at least
   eight genuinely distinct eligible worlds. Preserve all previous failures and document the
   amendment."
3. "Address both rapid-switching corruption and twin-world contamination. When environments cannot
   yet be distinguished, Baby must preserve uncertainty and protect existing knowledge rather than
   confidently merge incompatible information."
4. "Replace the duplicate examination row and correct the incomplete replay verification."

## 1. Hypotheses and established knowledge (`learner.py`)

Each memory now has an **established** part and a list of **unverified** tasks. She acts on both.
Only the established part counts as knowledge, is lent to a new world, and is what a well-learned
memory falls back to when she moves elsewhere.

An unverified task becomes established only if all of these hold:

- a run of agreeing tasks **followed** it, within the same stay (4 tasks, or 8 while the memory is
  young);
- no task that disagreed with the memory came in between;
- what those later tasks showed does not contradict it;
- every other memory has been contradicted by something near it, so none explains it as well;
- the memory has not just been repeatedly surprised.

While she does not know where she is, she identifies worlds as the Stage XVIII learner did. There
is one route into established knowledge.

**Proposed reading of "zero false stored knowledge":** zero in established knowledge, at every
task. False unverified assumptions are counted separately, with what they led to.

## 2. Transfer (row P3)

**Old measure.** Tasks until the curve pooled over lifetimes reaches 90%. One lifetime could flip
it, and it treated 48 lifetimes as independent when there were four D worlds.

**Proposed measure.**

1. A lifetime's score: share of D's 20 questions solved, averaged over D tasks 1 to 30.
2. Gain: that score minus the score of a learner new to D, same D world, seed and questions.
3. Average over seeds within each D world. **The D world is the unit.**
4. Mean over D worlds, with a two-sided 95% Student-t interval (7 degrees of freedom for 8 worlds).
5. Passes only if: at least 8 D worlds; the ceiling's lower bound is above zero; hers is above
   zero; and her mean gain is at least 80% of the ceiling's (your earlier 80% rule, kept).

**Why, without using any result of Baby's** (`dev_statistic.py`; control learners only, 32 used D
worlds, 2,000 drawn studies of 8 worlds x 6 seeds):

| Standing in for her | Share of the ceiling's gain | Proposed rule passes | Stage XVIII rule passes |
|---|---|---|---|
| a new learner given other training | 0% | 0.0% | 0.1% |
| 0.5% of the true facts | 38% | 0.0% | 0.3% |
| 1% of the true facts | 69% | 9% | 10% |
| 3% of the true facts | 97% | 99% | 73% |
| all of them (the ceiling itself) | 100% | 99% | 83% |

The "lower bound above zero" part alone passes a no-transfer learner 1.8% of the time (nominal
2.5%). The Stage XVIII rule fails the ceiling itself 17% of the time.

**Say plainly:** the audit showed that a paired rule like this would have been much easier for her
than the old one on the Stage XVIII run. The table above is the reason to change; that run stays
failed.

**On used worlds now** (12 D worlds): her gain 12.8 points [6.5, 19.2], ceiling 13.7 [7.1, 20.2],
ratio 0.94. Drawing 8 of those 12 worlds, the row passes about 93% of the time. In 3 of the 12
worlds even the ceiling gains under 4 points: some worlds have little to transfer.

## 3. Rows

| Row | Requirement | Rehearsal on used worlds |
|---|---|---|
| P0 | at least 8 usable sets, so 8 D worlds | not applicable |
| P1 | A on return, before practice: at least 90%, drop at most 5 | 99.7%, drop 0.3 (strict 94.5%) |
| P2 | first 10 tasks back in A: at least 90% | 98.9% |
| P3 | transfer, as above | passes |
| **P4 (new)** | A's own memory, picked by the examiner, on a second set of 20 A questions: drop at most 3 after B and C | 100% and 100% |
| P5 | actions from another world's memory: under 2% | 0.20% |
| **P6** | no false established fact after any task | none in 26,400 tasks |
| P7 | learned memory under 16,000,000 bytes, every run of the new learner | 13,370,354 |
| P8 | the new learner's runs repeat identically | 220 of 220 |
| **P9 (new)** | after A, B, C are learned, switching every 3 to 12 tasks: no false established fact, and A, B, C each at least 90% afterwards | 0 of 44; 99% |
| **P10 (new)** | twin world: false established knowledge in at most 1 lifetime in 16; A at least 90% after each twin visit | 1 of 44; 99.4% |
| **P11 (new)** | switching every 6 and every 12 tasks from birth: false established knowledge in at most 1 lifetime in 16, each | 1 of 44 and 0 of 44 |

P4 replaces the row that repeated P1. It separates damage to what is stored from the problem of
recognising the world. It fails only if something from B or C reaches A's memory.

**P10 and P11 are not zero on purpose.** Before anything has contradicted her, a twin looks exactly
like the world it copies. I set 1 in 16 after seeing development rates of about 1 in 40. You may
want it stricter or looser.

## 4. Rapid switching and the twin: measured

Lifetimes ending with false **established** knowledge, 34 per cell, on a seed block that no
setting was tuned on (Stage XVIII learner against the new one):

| Schedule | Stage XVIII | New |
|---|---|---|
| switching after learning | 0 | 0 |
| every 12 tasks from birth | 1 | 0 |
| every 6 tasks from birth | 16 | 1 |
| twin world | 32 | 1 |

After the twin, A's questions: 39% before, 95% now.

**What it costs and what is still weak:**

- Task success at 12-task switching from birth falls from 88.9% to 79.6%, at 6 tasks from 72.1% to
  67.5%. After learning (93.9% against 94.5%) it hardly changes; in the twin schedule it rises.
- She is slow to commit. At 12-task switching she establishes about 320 facts where the old learner
  kept 2,650; at 6 tasks almost none. She still acts on assumptions.
- Assumptions are often wrong when worlds change fast: false ones are present in 79% of tasks at
  6-task switching. Those tasks succeed 64% of the time against 78% without.
- The twin world itself is only partly learned (58% of its questions after one visit, 76% after
  two), because she will not commit what she cannot tell apart.
- In the main lifetime, false assumptions are present in 1.2% of tasks; those succeed 21% of the
  time against 96%.

## 5. Preserved abilities

- Inside one world: identical to the Stage XVII learner, 24 of 24 lifetimes (actions, facts,
  examination answers).
- Stage XVI (a rule changes inside a world): all six rows pass; recovery 14 tasks, as Stage XVIII;
  a changed law taken for a new world 7 of 48, as before. First-try success when an old law returns
  fell from 93.1% to 91.7% (needs 85%).
- Tests: 13 of 13 (Stage XVIII and the new ones).

## 6. Replay and verification

Stage XVIII's protocol said its replay recomputed every row; it did not. Now:

- the record holds, per task, which memory was acted from and every change to established and
  unverified facts;
- `study.py replay` runs every logged action through the worlds with **no learner** and recomputes
  P1 to P6, P9 to P11 and every reported figure from the record;
- `study.py verify` runs the new learner again on every lifetime and schedule, requiring identical
  records (P8) and re-measuring memory (P7). Replay alone does not cover P7 or P8.

On the rehearsal: 146,784 learning tasks and 255,200 questions replayed with 0 disagreements and
every row recomputed equal; 220 runs repeated with 0 differences. The rehearsal record (9 MB,
`dev/rehearsal-1/record.json.gz`) is kept on disk and not committed.

## 7. Fresh worlds

- Twelve authors, one world each, from `AUTHOR_BRIEF.md`. One author per world, because two of
  last time's worlds from one author were near copies in form.
- The brief now says what made half of last time's worlds unusable (locks that leave no long chain
  completable, or no trap), and warns against passing world text on a command line.
- Eligibility as before, plus: no fresh world may overlap an earlier fresh one by 70% or more in
  prerequisite or lock pairs. This catches copies, not a shared style.
- Sets: one per eligible world (see `PROTOCOL.md`). At least 8 usable sets. Seeds from 99001: 6 per set
  for 8 sets, never fewer than 48 lifetimes.

## 8. Fallbacks

| | Condition | What happens |
|---|---|---|
| F1 | fewer than 8 usable sets | no run. Authors replace only worlds that failed eligibility |
| F2 | transfer not measurable (ceiling's lower bound not above zero) | P3 is not passed; no other measure takes its place |
| F3 | run interrupted before a summary is saved | delete the partial results, rerun the identical commit, record it |
| F4 | code defect found after fresh worlds exist | nothing is judged from them; fix on used worlds, register again, new worlds |
| F5 | replay or verification disagrees | not passed |
| F6 | any row fails | not passed; Stage XIX is not started |

## 9. How the development went

Some twenty designs and settings were tried (`DEVELOPMENT.md`). Seed blocks 77001, 91001 and
95001 were used to choose them; block 97001 and the rehearsal's lifetimes were not. Nine written
constants were added to the learner. The first twelve lifetimes understated the twin problem, so
trust the untouched block's figures.

## What I need from you

1. Approve or change the reading of "zero false stored knowledge" (established only).
2. Approve or change the transfer rule (P3).
3. Approve or change P4, and the P10 and P11 thresholds (1 in 16).
4. Say go for registration: I would then add the one-time `final` command, commit (freezing the
   learner), and only after that start the twelve authors.
