# Stage VI experiment sequencing

[Owner report](OWNER_REPORT.md) · [Protocol and unchanged advancement gates](protocol.json) · [Development selection](selection.json) · [Formal raw results and independent audit](results/official) · [Failure and law novelty diagnosis](results/diagnosis.json)

This stage retains every explanation consistent with observations and uses the Stage V evidence check. When at most 160 indexed explanations survive, it estimates follow-up action cost using a decision tree. Larger sets use the preceding per-cost disagreement rule. Stopping retains the Stage V modeled-confidence threshold. The exact comparator receives the same 1–3-state index and pays for it. For larger true machines the inherited fallback can represent evidence but its generalization is unverified here.

Three development worlds were used to compare the cost-tree and uniform-weight alternatives. Each produced perfect development predictions and goals. The cost-tree version spent fewer actions in both families and was selected before the fresh final run. The initial development audit notes source differences in the study harness that occurred after measurement; the policy and physical world remained unchanged. The second panel was independently replayed.

The final run uses 16 paired seeds, three boards per family, 80 paid units per board, a length-four query menu, 48 held-out predictions per board and 24 joint goals per world. Its evaluation, compute and memory budgets, resampling methods, comparators and promotion thresholds are preserved from Stage IV. Private three-state rules were excluded if exposed in Stage IV, Stage V or new development. Two-state boards came from fresh seeds, with 47 of 48 instances repeating a previously seen law. Every learner starts blank and sees only its own observations.

From the Project-Baby directory with Python 3.12, NumPy and psutil, run the following with unused output paths. The formal study requires a committed source tree and records that Git revision.

```powershell
py -3.12 -m unittest discover -s stage6 -t . -q
py -3.12 -m stage6.study --out stage6/results/replay-formal
py -3.12 -m stage6.verify stage6/results/replay-formal
```

The formal audit independently reconstructs each paid test, replays checkpoints and decisions, checks evidence consistency, evaluates paired opportunities, checks independent goal minima and recomputes intervals. Stage V was independently replayed from temporary copies, and the earlier Stage I–III regression was rerun. Measurements and checkpoints are preserved as byte-identical Git blobs.
