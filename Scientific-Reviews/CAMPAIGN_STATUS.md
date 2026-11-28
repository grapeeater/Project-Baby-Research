# Research campaign status: stopped after execution failures

## Outcome

The owner authorized proceeding with existing Codex usage and accepted the risk of consuming existing credits. Studio run `20261128T004436-c145ea` started three independent GPT-6.2 Sol assignments in parallel, with one GPT-6.2 Astra director task dependent on all three. Each Sol worker encountered a command-execution failure. The supervisor requested cancellation once the three-worker failure threshold was reached, as the owner required. Studio's final run status is `cancelled`; the three Sol tasks are `cancelled`, and Astra was still pending and was not invoked.

The three worker checkouts contained no completed report files. Consequently no research report, verified bibliography, architecture proposal, Astra verdict, or beginner-friendly final report has been completed. Do not treat search activity or the logs as scientific findings.

## Actual failure evidence

Each worker's command execution returned:

> Failed to create unified exec process: app runtime provisioning service is unavailable; refusing helper fallback

Each worker made two failed command attempts before the supervisor stopped the run. The prompts instructed workers not to retry failed calls; those additional attempts nevertheless occurred inside the running worker sessions. Sol-01 and Sol-03 also had file creation attempts fail with a Windows sandbox write violation; Sol-02 had not completed an output file when cancelled. These are observed errors, not proof of the exact underlying cause. No permissions or sandbox settings were weakened to bypass them.

The workers did perform web-search activity before cancellation. The event logs contain 8, 12 and 16 distinct web-search event IDs for Sol-01, Sol-02 and Sol-03 respectively; some are page-open actions rather than searches. The logs do not establish a completed or independently verified bibliography. Their interrupted event and error logs are preserved, unedited, as plain text in the corresponding `Research/Sol-01`, `Research/Sol-02`, and `Research/Sol-03` directories. The raw Studio run report is [STUDIO_RUN_REPORT.txt](STUDIO_RUN_REPORT.txt).

## Routing and usage

| Assignment | Requested model | Recorded session | Final Studio status |
| --- | --- | --- | --- |
| Sol-01 | `gpt-6.2-sol` | `01a21f9c-7659-7520-b27e-248399ab0582` | Cancelled after tool failures |
| Sol-02 | `gpt-6.2-sol` | `01a21f9c-797c-7e30-8ad3-1c78cc983e5c` | Cancelled after tool failures |
| Sol-03 | `gpt-6.2-sol` | `01a21f9c-77e3-7433-b234-631a1f2cf60d` | Cancelled after tool failures |
| Director | `gpt-6.2-astra` | Not started | Cancelled while pending |

These are requested model IDs and recorded sessions; Studio did not independently attest the provider's model identity. The interrupted workers produced no terminal usage record, so their exact token use and dollar cost are unknown. The account usage check showed 69% of the weekly allowance used and the same approximately 5.739-credit balance both before and immediately after the run. These snapshots can lag or round and are not a final billing audit. No credit purchase or external paid API call was made.

The run used a maximum of three concurrent workers, four total tasks, 25 minutes per task, and a 2 MiB process-output bound. The configured Studio dollar allocation was not a hard billing cap. All three worker processes were confirmed no longer running. The runner reported the original checkout unchanged at cancellation; only afterward were the interrupted logs and this status record preserved in the research workspace.

## Remaining work

The requested campaign remains unfinished. The actual runtime and sandbox write failures must be diagnosed or repaired through an authorized, supported route before a new campaign could reliably save the research. A new dispatch would be a new attempt and must not be launched automatically under the user's no-retry instruction. Existing projects and the Orchestrate Studio source were not modified.
