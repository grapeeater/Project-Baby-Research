# Project Baby · Newborn Stage III

Baby chooses how to investigate a job, observes what happened and pays the bill. Every eight jobs she uses her own earnings to update the estimated value of the strategy she used. The study tests whether that learning helps on familiar parcel deliveries and unfamiliar date-parsing jobs. [Owner report](OWNER_REPORT.md) · [Scientific assessment](ASSESSMENT.md)

## Watch a recorded decision

Double-click **Follow Stage III.cmd** in the Project-Baby folder. Choose **Formal experiment**. **What the tests changed** shows selected paid investigations and what happened when an independent replay skipped them. Select an example and click **Inspect the recorded job** to see what Baby knew at the time, what she bought, how its result changed her beliefs and what the job earned. The comparison and strategy tables summarize the whole experiment.

The viewer can stay open during a run or reopen afterward. Closing it stops the display. The separate worker continues to save jobs. During a run the window refreshes with sampled completed jobs. Afterward each full recording has one record per job, including jobs between live updates. **Stage I viewer** and **Stage II viewer** open the earlier experiments.

## Reproduce locally

Use PowerShell in the Project-Baby directory. The study uses Python 3.12, NumPy, psutil, the bundled Tk viewer and the frozen prior-stage sources and data. Use the interpreter and package versions in the [formal manifest](results/official/manifest.json) to replay the precise numerical implementation. The earlier project also uses its existing PyTorch installation.

```powershell
Set-Location "$env:USERPROFILE\Documents\DaveLM-Research-Lab\Project-Baby"
py -3.12 -m unittest discover -v
py -3.12 -m stage3.reproduce --dev --out stage3/results/replay-practice
py -3.12 -m stage3.reproduce --out stage3/results/replay-formal
```

Use a fresh destination each time. The final command runs a bounded worker for every registered world and method, then reconciles earnings, reconstructs decisions from observed feedback, restores every branch endpoint, compares the interventions against a second implementation and checks the prior-stage archives. The random streams, public choices, outcomes and economic statistics are reproducible. Time, process memory, compressed file headers and hashes containing those quantities can vary across machines or runs.

## Source and evidence

| What to inspect | Files |
|---|---|
| Research assumptions and supplied primitives | [Research basis](RESEARCH.md), [mathematical model](MODEL.md), [worlds](WORLDS.md) |
| Predeclared scope and gates | [Frozen protocol](protocol.json), [registration note](REGISTRATION.md) |
| Learning and experiments | [Controller](policy.py), [environment](world.py), [job runner](study.py) |
| Verification | [Economic analysis](analysis.py), [detached replay](verify.py), [paired interventions](effects.py), [independent intervention check](check_effects.py), [prior-stage regression](regression.py) |
| Official raw files | [Traces](results/official/traces), [scoring ledgers](results/official/ledgers), [checkpoints](results/official/checkpoints), [resource meters](results/official/resources) |
| Results and provenance | [Economic summary](results/official/summary.json), [selected investigations](results/official/effects.json), [descriptive diagnostics](results/official/diagnostics.json), [audit](results/official/audit.json), [disposition](results/official/decision.json), [file hashes](results/official/seal.json) |

A step in a trace records the two offered routes, prices and hint, the chosen strategy and its supporting evidence, any paid outcomes, the production result, each belief revision and any strategy update. Private scoring fields such as the true reader reliabilities live in the separate ledger. The viewer opens JSON and compressed JSON Lines. Binary checkpoints serve the local worker and verifier.

The memory ceiling is 16,000,000 bytes of learned state. The worker measures reachable active state each job, including owned NumPy buffers and the inherited skill. It streams checkpoints to disk at branch boundaries and measures a separate bound including a serialized copy and replay workspace. The full operating-system working set has a separate 512,000,000-byte ceiling. Physical action costs are in simulated credits. CPU and elapsed time are reported separately.

## Results figure

The [owner figure](figures/stage3-results.png) uses the audited summary and the full selected intervention sample. To regenerate it from the Project-Baby folder with the local document runtime, run the following.

```powershell
& "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" stage3/figures/plot.py stage3/results/official stage3/figures/stage3-results.png
```
