# Independent audit brief: final architectural campaign (Stage XVIII-c, development only)

Paste this to an auditor who did not do the work. It is read-only: do not edit learners or results, do not register, examine or promote, and do not delete anything.

## Context

Project Baby is a symbolic learner: no neural network and no training. It lives in `Project-Baby`, on branch `development/final-child-campaign`. Its classification is Child.

V4 Pro (`stage18c/learner_fix.py`, `Fixed`) is the current Stage XVIII-c development learner. The campaign claims the following, all in `stage18c/final/`:

1. **A flaw in V4 Pro.** At a "false alarm" (a search that ends back in the memory she left), Stage XVIII-b takes up a side copy that has already learned the search's tasks, then classifies those tasks against it (`stage18b/learner.py:318–333`). This self-certification lets look-alike experience enter the original memory under a non-contradicting label.
2. **A one-rule correction, B′.** `final/learner.py`, `PreSearch._search_on` and `PreSearchStayed._settle`; arm `fixb2`. At a false alarm she returns to the pre-search view and pending list, then files each search task through the ordinary settled `_add`.
3. **What B′ does (development evidence on used worlds).**
   - Look-alike panel: removes V4 Pro's 3 original-world losses with no new loss.
   - Stage XVI: passes all six rows on 8 seeds.
   - Changed-rule return: improves.
   - cycle12: removes the 2 false established facts.
   - Planning: 360/360.
   - Stage XVIII-b comparison: passes every row (P0–P10).
4. **Three alternatives were rejected on the evidence.**
   - Strict B fails Stage XVI A2.
   - Narrow A creates new false facts on cycle12 and cycle6.
   - A with B′ is identical to B′.
5. **The saved V4 Pro Stage XVI rows come from an earlier learner version** (`results/REPRO_NOTE.md`).

## Please check

1. **Mechanism.** Read `DIAGNOSIS.md`, then `final/learner.py`. Is the self-certification at the false alarm real, as described? Does B′ file the search tasks exactly as the settled path would? Is there any path by which B′ still judges a task against a memory that already learned it?
2. **Pre-registration.** Were `PLAN.md` and its addendum written before the runs they govern? Check file history and timestamps against the result files. Were any thresholds changed?
3. **Matched baselines.** Is every comparison made against rows computed in this campaign or shown to reproduce? Spot-check by rerunning, for example, `py -3.12 -m stage18c.final.run xvi <new file> fix,fixb2 72005 3`, and compare with `results/g2-xvi*.jsonl`.
4. **Results.** Recompute every table in `REPORT.md` section 5 with the analysis commands in its Reproduction section. Check `final/compare-fixb2/summary.json` against `dev/compare-fix-1/summary.json`.
5. **The reproducibility finding.** Rerun the command in `results/REPRO_NOTE.md` and confirm the 48/48 identities.
6. **Overclaiming.** Does the report present development evidence as graduation evidence, hide a regression, or claim something about Adolescent or Mature that the evidence does not support?
7. **Operations.** No pushes or merges; no new process exceeded three Baby workers apart from the disclosed overlap; no project files deleted.

Report findings as confirmed, plausible or not reproduced, with the command and output that support each.
