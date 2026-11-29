# Stage XIV audit scripts

Written by the audit session, not the implementation session. They read `stage14/results` and never
write inside the repository on their own: each writes next to itself. Run from `Project-Baby` with
`py -3.12 stage14/audit/scripts/<name>.py`. Saved outputs are in `../outputs`.

| Script | What it does | Output |
|---|---|---|
| `a14_gates.py` | Replays every logged action through its own physics and recomputes H1-H9. Writes `a14_D.pkl` (43 MB, not kept) | `gates.txt` |
| `a14_rerun.py` | Reruns all 948 learners against its own physics; checks logs, tasks, confidence, checkpoints, every written rule and every fact after every episode; counts obeyed and challenged unproven beliefs | `a14_rerun.out`, `a14_extras.pkl` |
| `a14_reach.py` | Independent reachability; compares each fresh prerequisite rule with every rule older families can produce | `reach.txt` |
| `a14_fix.py` | Stage XIII and XIV learners on the same seeds: `used`, or `<family> <first> <last> <workers>` | `a14_fix_*.jsonl` |
| `a14_fixsum.py` | Summarises the above (run inside the folder holding the `.jsonl` files) | `fix_summary.txt` |
| `a14_cost.py` | The unchanged Stage XIII learner on the final `change` and `alternate` tasks | `a14_cost.jsonl` |
| `a14_costsum.py` | Adaptation cost, XIV against XIII (needs `a14_D.pkl` and `a14_cost.jsonl` in the working folder) | `cost_summary.txt` |
| `a14_mem.py` | Wrong beliefs per checkpoint, share of probe links already proven, novelty of choice rules | `mem.txt` |
| `a14_conf.py` | Stated confidence under three readings | `conf.txt` |
| `a14_ck.py` | Wrong beliefs in every reachable and familiar checkpoint | `ck.txt` |
| `a14_g7.py`, `a14_g7b.py` | The `g7` 90012 lifetime: beliefs, chances to test, episode-by-episode trace | `g7_90012.txt`, `g7_90012_trace.txt` |
| `a13_rerun.py` | Shared driver and physics (from the Stage XIII audit) | |

The full rerun takes about two hours on eight workers; the rest take minutes, except `a14_fix.py` on
tier-2 worlds (about a minute per lifetime).
