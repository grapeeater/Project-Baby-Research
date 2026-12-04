# Why the saved V4 Pro Stage XVI rows do not reproduce: resolved

**Confirmed.** The saved rows `stage18c/dev/route-xvi-72001-3-fix.jsonl` (48 rows, arm `fix`, written 2026-12-02 19:16) were not produced by the committed V4 Pro learner. They are reproduced **48 of 48, exactly** (episodes, probes, false facts) by an earlier version of DeepSeek's fix: the routing candidate with adoption lineage simply switched off (`stage18c/xvi_quick.py` `NoAdoptKin`, i.e. `OpenTurnNoCleanHome` with `ADOPT_KIN = False`). The committed V4 Pro (`learner_fix.Fixed`, mismatch-conditional adoption lineage) gives the local rows that the post-Fable campaign found (41 of 48 equal to the saved rows), and these are identical, 48 of 48, to the routing candidate with lineage switched on (`OpenTurnNoCleanHome`).

**Mechanism (confirmed from the code and timestamps).** `dev_route.run_partial` resumes from an existing JSONL file keyed by `(family, condition, seed, arm)`. The `fix` rows were written about six hours before commit `487df4f` (2026-12-03 01:06). The arm name `fix` then pointed at the no-lineage version. After the learner was changed to the committed version, re-running the same command resumed the existing 48 rows and recomputed nothing (`route-xvi-72001-3-fix-2.json.gz`, 19:30, is byte-identical in size to `-1`). The record therefore carries an earlier learner's numbers under the final learner's name.

**Not the cause.** Numerical environment: numpy 2.4.2 was installed on 2026-02-17 and nothing has been installed since 2026-11-28. Worker reuse, batch shape, thread pinning and HEAD-versus-export were already ruled out (`diagnostic/xvi/repro/REPRO_FINDINGS.md`).

**Consequences.**
- V4 Pro's pooled recovery on seeds 72001–72003 is **16 tasks** (fails A2 on that three-seed pool). The FIX_RECORD figure "needed 14 … all six rows pass" belongs to the no-lineage version. On the eight-seed local pool V4 Pro passes all six rows (recovery 14).
- The post-Fable finding stands and is now explained: the campaign's "16 tasks, A2 fails" rejections of EvidenceReturn, UnverifiedAdoptionSearch and the search-settlement repair were comparisons against a different learner's rows.
- The changed-rule return rows (`dev/route-back-73001-3-fix.jsonl`, 19:30) and the look-alike rows (`dev/near-fix-branch.jsonl`, 20:21) were written after the change and do reproduce.
- Every comparison in this campaign uses rows computed in this campaign or rows already shown to reproduce here.

**Second record from the same earlier learner (confirmed this campaign).** The post-Fable campaign's mixed `fix,branch` changed-rule batch (the "81.7%" fix figure) is also the earlier learner: its 24 `fix` rows equal `noadoptkin` 24 of 24 and the committed V4 Pro only 7 of 24. The committed V4 Pro, run here, equals the saved `dev/route-back-73001-3-fix.jsonl` 24 of 24 (first five after return 0.85). Rows: `results/g3-back.jsonl`.

**Reproduce** (about 3 minutes, three workers):

    py -3.12 -m stage18c.final.run xvi stage18c/final/results/repro-xvi-72001-3-earlier-code.jsonl noadoptkin,candidate 72001,72002,72003 3

Then compare each arm's rows with `dev/route-xvi-72001-3-fix.jsonl` and with `diagnostic/xvi/repro/r1-batch/route-xvi-72001-3-fix.jsonl` on `episodes`, `probes`, `false_facts`, `false_rules` (`noadoptkin`: 48/48 saved, 41/48 local; `candidate`: 41/48 saved, 48/48 local).
