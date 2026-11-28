# Project Baby

**Newborn Stage V** verifies learned rules against paid observations and tests the cost of distinguishing remaining explanations. [Owner report](stage5/OWNER_REPORT.md) | [Paired results and reproduction](stage5/README.md)

**Newborn advancement study** tests whether Baby can build procedures and discover hidden state from her own experiments. [Plain-English findings](stage4/OWNER_REPORT.md) · [Text-only experiments and replication](stage4/README.md)

**Newborn Stage III** tests whether experience helps Baby choose better ways to investigate. Double-click **Follow Stage III.cmd** to watch a running experiment or revisit the saved evidence. [Owner report](stage3/OWNER_REPORT.md) · [Research assessment](stage3/ASSESSMENT.md) · [Reproduce Stage III](stage3/README.md)

**Newborn Stage II** added self-directed investigation. [Read the Stage II findings](stage2/OWNER_REPORT.md) · [Watch a recorded investigation](Watch%20One%20Investigation.cmd) · [Reproduce Stage II](stage2/README.md)

Baby is a local CPU experiment in learning when to pay for information before an irreversible action. The live viewer steps through actual decisions, observations, paid exploratory mistakes and revisions. The frozen study compares the same learned laws under three planners and a small independently trained GRU world model.

## Open the viewer

**Start Baby Viewer.cmd** opens the current Stage III viewer. For the original Stage I interactive session, run the following in PowerShell.

```powershell
Set-Location "$env:USERPROFILE\Documents\DaveLM-Research-Lab\Project-Baby"
py -3.12 viewer.py
```

**Start** runs a new interactive session on the displayed seed. **Pause** keeps the current state in memory. **Stop** ends the session while preserving its trace. **Reset** clears the in-memory session, and **Save trace** writes the observed actions to disk. Saved traces can be opened and replayed. The formal results tab reads the registered result summary. For a direct route to recorded evidence, open the summary or a compressed trace.

```powershell
py -3.12 viewer.py --summary results/official/summary.json
py -3.12 viewer.py --trace results/official/traces/1907-baby-transfer.jsonl.gz
```

The live demo and saved-trace viewer use Python and its bundled Tk toolkit. The formal CPU benchmark also uses the already installed PyTorch and psutil packages. The study manifest records the exact interpreter and library versions.

## Reproduce the experiment

From this directory, run the tests, followed by a rehearsal or full replication. Each study requires a new output directory. A rehearsal uses only seed 41. A full replication uses the eight registered seeds. Existing result directories are protected against overwriting.

```powershell
py -3.12 -m unittest discover -v
py -3.12 study.py --development --out results/replay-development
py -3.12 study.py --out results/replay-01
py -3.12 verify_evidence.py results/replay-01
```

The driver runs one worker at a time, sets one computational thread, uses below-normal Windows process priority and checks wall time and working set. Ctrl+C stops the active worker and records the stop. Source learning must qualify on every world before the driver opens the transfer phase. The raw score and rule outcomes are deterministic for the symbolic methods. Latency, memory allocator state and timestamps vary between executions.

## Files and evidence

| File or directory | Purpose |
|---|---|
| [Protocol](protocol.json) | Frozen budgets, seed allocation, acceptance gates and stopping rule |
| [Mathematical specification](SPEC.md) | Learning update, observable policy recurrence and cache equivalence |
| [Environments](ENVIRONMENTS.md) | Parcel families, native byte parser, public interface and supplied knowledge |
| [Learner](brain.py) and [GRU](recurrent.py) | Learned predictions and competing controllers |
| [Finite reference](reference.py) and [qualification](qualification.py) | Evaluator-only checks of every observable continuation |
| [Experience driver](engine.py) | Shared exploration, live sessions and scored decisions |
| [Study](study.py) and [worker](worker.py) | Budget enforcement, frozen assessments, CPU/memory and checkpoint collection |
| [Analysis](analysis_results.py) | Family-paired inference and coverage |
| [Evidence verifier](verify_evidence.py) | Rebuild discovery hashes, replay trace accounting, check checkpoint sizes and independently recompute results |
| [Recorded walkthrough](WALKTHROUGH.md) | Open specific parser decisions and a reader correction in the viewer |
| [Registered results](results/official) | Run status, manifest, qualification, summary and per-worker evidence |
| [Owner report](OWNER_REPORT.md) and [scientific assessment](ASSESSMENT.md) | Outcomes, transfer limits and research disposition |

Each worker writes its raw public action trace as compressed JSON Lines, a separate episode score ledger, resource counters, and a binary checkpoint of its whole planner. The scorer ledger includes private evaluator fields such as the episode variant. The policy receives only its public interface. Checkpoints use Python pickle and the registered interpreter. The transfer worker reloads its own matching source checkpoint. The viewer reads plain data traces and summaries.

Learned storage includes reachable Python objects, cache keys, branches, provenance, counters and owned native tensor storage. Process memory includes runtime libraries, allocators, scoring, synchronization and I/O. Separate instrumented planning replays measure Python workspace without adding tracing overhead to the timed decisions. Resource files report the combined high-water increment, storage still allocated afterward and the largest observed per-call transient allocation above the larger of its start and end allocation. Python tracing excludes native stacks and tensor kernels. Peak working set covers the full process.

The study uses a supplied typed interface and a bounded deterministic family. The residual-action proposal remains a separate, unimplemented research candidate in the [Phase II report](../Phase-II/ORIGINAL_COMPUTATIONAL_MECHANISMS.md).


The saved figure can be regenerated from the summary with the local Codex document runtime and its bundled ReportLab, PDFium and Pillow libraries.

```powershell
& "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" plot_results.py results/official
```
