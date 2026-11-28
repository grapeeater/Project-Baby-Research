# Newborn advancement experiment

[Plain-English findings](OWNER_REPORT.md) · [Combined verdict](results/decision.json)

## Reproduce locally

From the Project-Baby folder, use the project's Python 3.12 installation with NumPy and psutil. Choose unused output directories. Both studies run one bounded CPU worker at a time and save compressed checkpoints and machine-readable text results. Each formal study checks its source against the active Git revision.

```powershell
py -3.12 -m unittest discover -s stage4 -t . -v
py -3.12 -m stage4.study --out stage4/results/replay-workbench
py -3.12 -m stage4.verify stage4/results/replay-workbench
py -3.12 -m stage4.history_study --out stage4/results/replay-switchboard
py -3.12 -m stage4.history_verify stage4/results/replay-switchboard
py -3.12 -m stage4.combined --workbench stage4/results/replay-workbench --history stage4/results/replay-switchboard --out stage4/results/replay-decision.json
```

Add `--dev` to a study command for its three practice worlds. Formal evaluation uses 16 independently seeded worlds per study, with disjoint seed sets. Original measurement times and memory meters are kept in the raw results. Fresh runs will have different timings. To rerun the earlier developmental checks use `py -3.12 -c "from stage4.regression import run; print(run()['status'])"`. [Prior-stage receipt](prior_regression.json)

## What was supplied and what was learned

**Workbench.** Each station exposes two visible markings, four possible buttons, a dial with levels zero through three, and visible wires. Goals specify which stations must reach three. The agent is given a bias to pursue progress on a goal or a connected station, along with an option to store a procedure when it observes all three advances on one station. Which button works at each level, which marking warrants reusing a rule, when a wire blocks progress, and the actual procedures come from interactions. A wrong press costs one action. Every method has the same action budget, observable state and episode-local memory for failed attempts. The conventional controls learn a categorical action model with exact context exceptions, either using primitive planning or learned sequences. The scorer checks physical minima, actions from separately acquired procedures, changed rules, unaffected knowledge and frozen transfer. [Protocol](protocol.json) · [Learner](learner.py) · [World](world.py) · [Audited traces and checkpoints](results/official)

**Switchboard.** A test starts a machine from the same hidden initial state, submits a word over three buttons, then reads one binary light. Each button and read costs one unit. The learner can buy any word up to length four within its 80-unit allowance per machine. It tries to split apparently identical histories when a later sequence of buttons gives different results. After training it predicts lights for unseen words of length five through twelve and writes a single program for two or three separately learned machines. A suffix-frequency learner and a conventional learner that tracks all 42,042 minimal candidate machines of one to three states receive the same feedback. That exact control receives a correct finite upper bound and pays for its candidate bank. Baby's observation table can acquire new predictive distinctions without being told the actual state count. This stage uses a separate, explicitly typed interface. Cross-domain discovery of which interface to use was outside the evaluation. [Protocol](history_protocol.json) · [Learners](history_learner.py) · [Audited decisions](results/history-official)

The workbench follows the Phase II proposal to test guarded substitution across objects, drawing on earlier work on learned action rules and reusable action sequences. The switchboard follows observation-table learning with counterexamples. Here the learner must find its own counterexamples through paid experiments. The classical theorem assumes access to a teacher that can check equivalence. [Phase II research](../../Phase-II/ORIGINAL_COMPUTATIONAL_MECHANISMS.md) · [Pasula, Zettlemoyer and Kaelbling](https://people.csail.mit.edu/lsz/papers/pzk-jair07.pdf) · [Botea and colleagues](https://www.cs.cmu.edu/afs/cs/project/jair/pub/volume24/botea05a.pdf) · [Angluin](https://doi.org/10.1016/0890-5401(87)90052-6)

## Scientific assessment

The workbench’s supplied state was sufficient for a learned primitive planner to reach the physical minimum. Baby also reached it and used independently acquired procedures on all 384 composition episodes. The ablation that removed stored procedures achieved the same success and interaction cost. In the changed-rule phase Baby’s flawless rate rose from 62.5% in the first eight episodes to 100% in the last eight, averaged across the 16 worlds. Familiar performance was 100% flawless before and after. [Workbench comparison](results/official/summary.json) · [Sequence and acquisition evidence](results/workbench_diagnosis.json)

The switchboard experiment made the missing information consequential. During development we corrected how Baby handles unknown observations and locates distinguishing continuations after a contradiction. Across 16 fresh paired worlds her three-state long-sequence accuracy exceeded the suffix-frequency learner by 13.72 percentage points (paired 95% interval +9.55 to +18.19). It trailed the exact conventional learner by 6.55 points (−9.07 to −4.17). Her joint-goal success difference against the exact learner was −5.21 points (−12.50 to 0). These intervals resample worlds. Repeated words and boards within a world are not independent replicates. The exact control used more computation and memory. On two-state boards, for instance, it used 7.06 worker CPU seconds and 5.83 MB at peak, against Baby’s 0.41 seconds and 0.034 MB. Both stayed within the prespecified budgets. [Paired comparisons and costs](results/history-official/summary.json) · [Advancement criteria](history_protocol.json)

After the decision, an exhaustive finite-state comparison showed that Baby’s deployed models matched every possible button sequence on 48/48 two-state and 26/48 three-state boards. All 22 imperfect boards admitted a counterexample within the allowed four-button training length. Finding it in advance had a cost. On 25 three-state boards, Baby spent a total of 381 additional units after her observations had already identified a unique model within the conventional learner’s hypothesis class. The exact control’s finite upper bound matters for interpreting this result. These checks used sealed data and contributed no training feedback. [Individual counterexamples](results/history_model_diagnosis.json) · [Evidence and costs](results/predictive_error_diagnosis.json)

The workbench audit replayed 137,236 public actions and restored 672 checkpoints. The switchboard audit replayed purchased tests and independently checked shortest solutions. We amended one timing check after measurement. Windows reported zero process CPU ticks for two short workers that recorded positive elapsed and decision time. The receipt preserves the measured values and both verifier hashes. [Workbench audit](results/official/audit.json) · [Switchboard audit](results/history-official/audit.json) · [Combined decision and artifact hashes](results/decision.json)

To regenerate the diagnostic evidence separately from the published files, run these commands from Project-Baby:

```powershell
py -3.12 -m stage4.combined.workbench_diagnosis stage4/results/official stage4/results/replay-workbench-diagnosis.json
py -3.12 -m stage4.combined.history_diagnosis stage4/results/history-official --output stage4/results/replay-history-diagnosis.json
py -3.12 -m stage4.combined.query_costs stage4/results/history-official --output stage4/results/replay-query-costs.json
```
