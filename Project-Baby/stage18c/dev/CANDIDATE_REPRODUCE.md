# Stage XVIII-c routing candidate: reproduction commands

These commands use development worlds only. They are for Fan Diesel/local heavyweight evaluation;
do not treat the examined worlds as fresh. Keep at most three experiment workers running across
all active sessions.

Cloud evidence in this branch is summarized in `route-worklog.md`. The local commands below are
intended to confirm or refute the candidate at adequate scale.

## Focused Stage XVI development rows

From `Project-Baby` on Fan Diesel:

```bat
py -3.12 -m stage18c.dev_route xvi 3 3 branch,openturnnoclean 72001
py -3.12 -m stage18c.smoke_xvi alpha,beta,s2,g7,k1,k3,k5,f6 branch,openturnnoclean 3 72004,72005,72007,72008,72009 alternate
```

Outputs:

- `stage18c/dev/route-xvi-72001-3-branch-openturnnoclean.jsonl` and `.json.gz`
- `stage18c/dev/focus-xvi-alpha-beta-s2-g7-k1-k3-k5-f6-branch-openturnnoclean-72004-72005-72007-72008-72009.jsonl`

Seed 72006 remains unusable because it lacks an unaffected probe for k1.

## Failed Stage XVIII-b lifetime

```bat
py -3.12 -m stage18c.dev_failed branch,openturnnoclean 2
```

Output: `stage18c/dev/route-failed-audit-branch-openturnnoclean.json`

## Changed-rule retention

```bat
py -3.12 -m stage18c.dev_route back 3 3 branch,openturnnoclean
```

Outputs: `stage18c/dev/route-back-73001-3-branch-openturnnoclean.jsonl` and `.json.gz`

## Look-alike worlds

Full development check over all world sets at the three most relevant agreement levels:

```bat
py -3.12 -m stage18c.dev_near 2 3 branch,openturnnoclean 0.45,0.6,0.75
```

Outputs: `stage18c/dev/near-branch-openturnnoclean.jsonl` and `.txt`

Small alternating look-alike/source probe, first world set only:

```bat
py -3.12 -m stage18c.dev_nearmix 3 3 branch,openturnnoclean 0.75 0
```

Output: `stage18c/dev/nearmix-0-3-branch-openturnnoclean.jsonl`

## Full Stage XVIII-b comparison, replay and verification

```bat
py -3.12 -m stage18c.study compare stage18c/dev/compare-candidate-1 6 candidate
py -3.12 -m stage18c.study replay stage18c/dev/compare-candidate-1
py -3.12 -m stage18c.study verify stage18c/dev/compare-candidate-1
```

Outputs are under `stage18c/dev/compare-candidate-1/`.

## Unit tests

```bat
py -3.12 -m unittest stage18c.test_stage18c stage18c.test_branch
```

No command registers anything, creates fresh worlds, or performs a formal evaluation.
