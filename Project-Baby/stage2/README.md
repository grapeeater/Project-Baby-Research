# Newborn Stage II

The scheduler decides whether to pay to test one of two readers before committing to a real parcel or streaming-date job. It also uses free evidence from the job it chooses. The reproducible Stage I skill executes the move or parse and binds its reading to an output.

## Watch an investigation

[Watch one verified test and its eight-job replay](../Watch%20One%20Investigation.cmd). The viewer opens the actual trace at the selected job. To inspect another recorded intervention from the command line, run `py -3.12 -m stage2.replay --seed 3109 --domain parcel --scenario recurrence --job 41`.

Double-click **Start Baby Viewer.cmd** in the Project-Baby directory. The upgraded viewer opens the **Investigations** tab. **Start** begins a live run at the displayed seed. The candidate table shows the estimated benefit of each test, the posted price, and the selected action. Choose a recorded decision to see the paid result, the probability revision, the subsequent route, and net earnings. **Pause**, **Stop**, **Reset**, and **Save trace** operate on this local session. The **Stage I · Planning** menu opens the original experiment.

From PowerShell in the Project-Baby directory, use these commands to jump directly to the registered summary or a recorded Baby trace.

```powershell
py -3.12 stage2_viewer.py --summary stage2/results/official/summary.json
py -3.12 stage2_viewer.py --trace stage2/results/official/traces/3109-baby.jsonl.gz
```

Official traces with verified hashes can display **Matched offline replay** for selected decisions. The replay holds future job opportunities and potential outcomes fixed and omits one test or one observation. It measures what changed in the following eight jobs. Live and detached traces show only recorded outcomes.

## Run and verify

Use the installed Python 3.12, Tk, and psutil. The study runs one CPU worker at a time. Its worker deadlines, common physical action limits, 512 MB process ceiling, and 16 MB learned-memory ceiling are in the frozen protocol. New runs refuse an existing output directory. Ctrl+C stops the worker and records an interruption.

```powershell
py -3.12 -m unittest discover -v
py -3.12 -m stage2.study --dev --out stage2/results/replay-development
py -3.12 -m stage2.study --out stage2/results/replay-full
py -3.12 -m stage2.verify stage2/results/replay-full
```

The verifier replays every decision, checks private potential outcomes against actual rewards and public records, verifies paired economic intervals and writes matched interventions. Timing and allocator measurements vary between runs. Behavioral choices and registered scores should reproduce on the recorded interpreter.

| Artifact | Contents |
|---|---|
| [Owner report](OWNER_REPORT.md) | Findings and developmental decision |
| [Scientific assessment](ASSESSMENT.md) | Quantitative comparisons, recovery, limitations and costs |
| [Protocol](protocol.json) | Prespecified budgets, replication and promotion criteria |
| [Model](MODEL.md) and [worlds](WORLDS.md) | Priors, learned laws, decision rule, environment and information boundary |
| [Policy](policy.py), [environment](world.py), [inherited skill](skill.py) | Runnable implementations |
| [Frozen study manifest](results/official/manifest.json) | Exact source hashes, revision, seeds and runtime |
| [Summary](results/official/summary.json), [audit](results/official/audit.json), [matched replays](results/official/effects.json) | Results and cross-checks |
| [Evidence directory](results/official/) | Compressed action traces, scoring ledgers, CPU and memory measurements, and per-branch checkpoints |
| [Stage I](../OWNER_REPORT.md) | Original implementation and audited findings |

The output skill is reconstructed from the existing archived Stage I public discovery trace. The Stage II source and official run start with blank beliefs about the new readers and their volatility. No user account controls or online services are used by the experiment.
