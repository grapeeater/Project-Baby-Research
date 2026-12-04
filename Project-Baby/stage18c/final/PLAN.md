# Final campaign: comparison panel and failure conditions

Written on 2026-12-04 before any candidate (B or A) was run. Development on used worlds and seeds only. Nothing is registered, examined or promoted. No requirement or threshold is changed.

## Arms

| Name | Learner | Role |
|---|---|---|
| `fix` | `stage18c/learner_fix.py` `Fixed` (DeepSeek V4 Pro, `487df4f`) | baseline |
| `evidencerouting` | `stage18c/learner_campaign.py` `EvidenceRouting` (`eec4ac3`) | baseline |
| `branch` | `stage18c/learner_branch.py` `Branching` | reference (no routing, no retention) |
| `fixb` / `erb` | correction B over V4 Pro / EvidenceRouting | candidate |
| `fixa` / `era` | narrow correction A over V4 Pro / EvidenceRouting | paired control, candidate |
| `fixab` / `erab` | both | only if B and A each show a benefit |

All are in `stage18c/final/learner.py`. Every run uses `stage18c/final/run.py`: fresh process per lifetime, BLAS threads pinned, at most three workers.

## Matched baselines (reused, not re-run, where the environment is shown to match)

| Check | Baseline rows | Environment evidence |
|---|---|---|
| Look-alike panel, 54 cases | `dev/near-fix-branch.jsonl` (fix, branch), `dev/near-evidencerouting.jsonl` | all 162 reproduced field-for-field on this machine by `diagnostic/panel_v3.py` |
| Stage XVI, eight seeds | `diagnostic/xvi/repro/r1-batch/route-xvi-72001-3-fix.jsonl` + `diagnostic/xvi/fix-487df4f-72004-72005-72007-72008-72009.jsonl` | local, repeatable; the hard seeds are re-run here first as an environment check |
| Changed-rule return | `dev/route-back-73001-3-fix.jsonl` | 24/24 rows re-matched in `campaign/baseline-recheck` |
| P6 lifetime, safety cases, planning | `dev/route-failed-fix-branch-1.json.gz`, `campaign/safety-targeted.jsonl`, `campaign/planning-adopted.jsonl` | fix rows re-run here alongside candidates where cheap |
| XVIII-b comparison | `dev/compare-fix-1/summary.json` | 324/324 repeat runs identical (FIX_RECORD) |

## Order and failure conditions

Stop at the first required row a candidate fails, and report it rather than tune.

**S1. Look-alike panel (54 cases per arm).** A *loss* is a lifetime in which original-world acting is below original-world established-only (`a_acting < a_alone`). Baselines: V4 Pro 3, EvidenceRouting 7, branching 0.
- Critical: any lifetime with a false established fact.
- B is disproved if any of the ten identified losses persists (q11/990102/.75 included).
- Narrow A is disproved if any of the eight retention losses persists.
- Meaningful regression (investigate before proceeding): a new loss not in the baseline; or pooled similar-world (D) acting or D established-only falling by more than 5 points at any agreement level.

**G1. Stage XVI hard seeds 72002, 72005, 72007** (48 lifetimes), against local V4 Pro on the same rows. Reported per row; no pass/fail on three seeds alone.

**G2. Stage XVI, all eight seeds** (72001–72005, 72007–72009; 128 lifetimes). Required: all six pooled rows pass the existing thresholds (A1 ≥ .75, A2 ≤ 15, A3 ≥ .95, A4 ≥ .85, A5 ≥ .95, A6 = 0). Local V4 Pro passes all six (.852 / 14 / .970 / .909 / .995 / 0).

**G3. Changed-rule return** (24 lifetimes, 73001–73003). V4 Pro: 85.0% of the first five affected tasks back. A drop of more than 5 points is a meaningful regression.

**G4. Contamination cases.** The failed P6 lifetime and the selected cycle12, twin, cycle6 and protect schedules. Critical: any false established fact beyond V4 Pro's (cycle12 99002 has two under V4 Pro).

**G5. Planning and preservation probes** (360, Stage XVII worlds m1 and m2). Required: 360/360, as V4 Pro.

**G6. Learned memory** ≤ 16,000,000 bytes (P7), measured in the comparison.

**F. Final candidate only.** Full XVIII-b comparison (`stage18c.study compare`), all rows judged by Stage XVIII-b's unchanged `judge`; passive replay with zero disagreements; independent repeat run of every lifetime, all identical.

## Outcomes

- **A (sustainable correction):** a candidate removes the diagnosed losses, passes every required row above, adds no new false knowledge, and does not add complexity beyond the correction itself.
- **B (fundamental limitation):** the losses cannot be removed without failing required rows, or corrections keep producing interconnected regressions.
- **C (insufficient evidence):** reproducibility or other blockers prevent a defensible conclusion.

## Addendum, written after B failed G2, while B′'s first panel (S1) was running and before any of its results were read (only progress lines had been printed)

B failed G2 (pooled recovery 16 tasks against 15); narrow A passed S1, G2 and G3. One second form of B, **B′** (`fixb2`, `PreSearchStayed`), files a false alarm exactly as if she had never left (every search task through the ordinary settled `_add`, from the pre-search view) so that a real rule change met during the search is kept. It is tested once, under the same conditions as B: S1 first (none of V4 Pro's three losses may persist; no new loss; D within 5 points), then G2 (all six rows). If B′ fails either, B is closed and A goes on alone. If B′ passes both, `fixab2` (A with B′) is run on S1 and G2 before choosing the final candidate. No further forms of B.

## Reserved

Fresh worlds and seeds, registration, Stage XIX, promotion: untouched.
