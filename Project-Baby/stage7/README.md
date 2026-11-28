# Stage VII predictive-disagreement experiment

[Owner report](OWNER_REPORT.md) · [Preregistered selection](selection.json) · [Formal results and independent audit](results/official) · [Decision](results/decision.json) · [Information bound and error diagnosis](results/diagnosis.json)

Stage V remains the working baseline. The Stage VII research candidate keeps its evidence-consistent set of rules and estimates each affordable experiment's effect on disagreement across 81 fixed probe sequences. It samples at most 384 surviving rules using deterministic indices. No test labels, objectives or world identifiers enter its choice. The selected hybrid also uses Stage V's posterior stopping threshold. That stopping rule and the candidate's probe-limited stop produced errors in the formal experiment. Neither is certified safe by these results.

Three fresh development worlds compared the predictive policy, Stage V baseline, and their hybrid. The hybrid was selected before the 16 fresh paired worlds because it preserved the observed accuracy and used fewer actions than the Stage V baseline in both families. The development results are exploratory. The final comparison included the unchanged exact-model, suffix, and Stage IV controls, using the original advancement gates, budgets and independent Stage IV evaluation machinery.

The formal three-state world generator rejects laws used in prior stages and development. Two-state laws recur because the finite family has been exhausted. Both learners receive the same one-to-three-state search grammar and all acquisition remains bounded by 80 button/read actions per board.

The information bound assumes a uniform eligible three-state law, exact identification with zero errors, free knowledge of excluded and peer laws, and one full bit from every paid observation. The cheapest one-, two- and three-action queries number one, three and nine. Even with these favorable assumptions, identifying one of the remaining 41,743 rules requires at least 15.35 bits and 43.40 actions on average. This bound does not cover approximate prediction, restricted objectives, or distributions concentrated on fewer rules. It is not a proof that advancement is impossible.

From the Project-Baby folder with Python 3.12, NumPy and psutil, run these commands with unused output paths:

```powershell
py -3.12 -m unittest discover -s stage7 -t . -q
py -3.12 -m stage7.posthoc.information_bound
py -3.12 -m stage7.study --out stage7/results/replay-formal
py -3.12 -m stage7.verify stage7/results/replay-formal
```

Formal study source is sealed to the Git revision in its manifest. Evaluation outcomes and binary checkpoints are archived in full. Auditing independently replays every paid action, checkpoint and prediction, checks retained rules against evidence, reconstructs physical goal minima and verifies paired intervals. Stage V's recorded decision and its Stage VI independent replay receipt were checked. Stage VI remains archived as an unsuccessful experiment.
