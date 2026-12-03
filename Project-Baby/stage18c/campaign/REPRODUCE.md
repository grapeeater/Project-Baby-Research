# Development run notes

All commands start in Project-Baby and use Python 3.12 on previously used worlds and seeds. Run the listed commands serially unless the total worker count across all Baby sessions stays at or below three. Use a new path when capturing a fresh trace. The JSONL evaluation commands resume against the named output and append completed rows.

## Exact failure and focused controls

    py -3.12 -m stage18c.campaign_trace stage18c/campaign/cycle12-fixed-search-trace.jsonl
    py -3.12 -m stage18c.campaign_trace stage18c/campaign/cycle12-search-trace.jsonl --arm search --limit 288
    py -3.12 -m stage18c.campaign_trace stage18c/campaign/cycle12-adoptionsearch-trace.jsonl --arm adoptionsearch --limit 288
    py -3.12 -m stage18c.campaign_probe back stage18c/campaign/back-route-trace.jsonl
    py -3.12 -m stage18c.campaign_probe near stage18c/campaign/near-route-trace.jsonl
    py -3.12 -m stage18c.campaign_eval near stage18c/campaign/near-corrected-dispatch.jsonl tiebreak,adopted,corroborated,accumulated 1
    py -3.12 -m unittest stage18c.test_campaign stage18c.test_stage18c stage18c.test_branch
    py -3.12 -m stage18c.dev_route xvi 3 2 search 72001
    py -3.12 -m stage18c.dev_route xvi 3 1 adoptionsearch 72001
    py -3.12 -m stage18c.dev_route xvi 3 1 corroborated 72001

## Additional isolated changes and regression checks

    py -3.12 -m stage18c.campaign_trace stage18c/campaign/cycle12-fixed-settlement-trace.jsonl
    py -3.12 -m stage18c.campaign_trace stage18c/campaign/cycle12-suffix-trace.jsonl --arm suffix --limit 288
    py -3.12 -m stage18c.campaign_trace stage18c/campaign/cycle12-evidencereturn-trace.jsonl --arm evidencereturn --limit 288
    py -3.12 -m stage18c.dev_route xvi 3 1 suffix 72001
    py -3.12 -m stage18c.dev_route xvi 3 1 evidencereturn 72001
    py -3.12 -m stage18c.dev_route xvi 3 1 accumulated 72001
    py -3.12 -m stage18c.dev_route xvi 3 1 adopted 72001
    py -3.12 -m stage18c.dev_route xvi 3 1 discriminate 72001
    py -3.12 -m stage18c.dev_route back 3 1 adopted
    py -3.12 -m stage18c.dev_route back 3 1 discriminate
    py -3.12 -m stage18c.campaign_eval back stage18c/campaign/back-discriminating.jsonl discriminate 1
    py -3.12 -m stage18c.campaign_eval safety stage18c/campaign/safety-targeted.jsonl evidencereturn,adopted 1
    py -3.12 -m stage18c.campaign_eval planning stage18c/campaign/planning-adopted.jsonl fix,adopted 1
    py -3.12 -m stage18c.campaign_eval near-panel stage18c/campaign/near-adopted-panel.jsonl adopted 1
    py -3.12 -m stage18c.campaign_eval mix stage18c/campaign/mix-adopted.jsonl adopted 1
    py -3.12 -m stage18c.campaign_eval mix stage18c/campaign/mix-fix.jsonl fix 1
    py -3.12 -m stage18c.dev_route failed 1 adopted,discriminate

## Combined regression check

    py -3.12 -m stage18c.campaign_trace stage18c/campaign/cycle12-evidencerouting-trace.jsonl --arm evidencerouting --limit 288
    py -3.12 -m stage18c.dev_route xvi 3 1 evidencerouting 72001
    py -3.12 -m stage18c.dev_route back 3 1 evidencerouting
    py -3.12 -m stage18c.study compare stage18c/campaign/compare-evidencerouting 2 evidencerouting --keep-parts
    py -3.12 -m stage18c.study replay stage18c/campaign/compare-evidencerouting 1
    py -3.12 -m stage18c.study verify stage18c/campaign/compare-evidencerouting 2 stage18c/campaign/repeat-evidencerouting
    py -3.12 -m stage18c.campaign_eval near stage18c/campaign/near-evidence-routing.jsonl discriminate,evidencerouting 1

## Broader combined validation and baseline discrepancy

    py -3.12 -c "from pathlib import Path; import stage18c.dev_route as m; m.DEV=Path('stage18c/campaign/baseline-recheck'); m.main(['back','3','1','fix'])"
    py -3.12 -m stage18c.campaign_eval planning stage18c/campaign/planning-evidencerouting.jsonl evidencerouting 1
    py -3.12 -m stage18c.campaign_eval mix stage18c/campaign/mix-evidencerouting.jsonl evidencerouting 1
    py -3.12 -m stage18c.dev_route failed 1 evidencerouting
    py -3.12 -m stage18c.dev_near 2 1 evidencerouting 0.45,0.6,0.75
    py -3.12 -m stage18c.campaign_probe near stage18c/campaign/near-q9-original-loss.jsonl --key q9,q10,q11,q12 --seed 990101 --share 0.45 --candidate evidencerouting

## Follow-up to the original-world regression

    py -3.12 -m stage18c.campaign_eval near-recovery stage18c/campaign/near-verified-choice.jsonl verifiedchoice 1
    py -3.12 -m stage18c.dev_route xvi 3 1 verifiedchoice 72001
    py -3.12 -m stage18c.campaign_eval near-recovery stage18c/campaign/near-verified-retry.jsonl verifiedretry 1
    py -3.12 -m stage18c.dev_route xvi 3 1 verifiedretry 72001

The verified-retry Stage XVI run was intentionally stopped after 15 of 48 completed rows, because the completed look-alike control found a serious loss of established knowledge. Those rows are preserved in [xvi-verifiedretry-incomplete.jsonl](xvi-verifiedretry-incomplete.jsonl). The ordinary command above will run or resume the complete case list.

To start independent repeat work while the initial comparison is running, the optional single-worker command below writes only to the repeat directory. The usual verify command consumes these independent results after that worker completes.

    py -3.12 -u -c "from pathlib import Path; from stage18b import study as b; from stage18c import study as m; f=b.load(b.HERE/'results'); tasks=[tuple(t)+('evidencerouting',) for t in f['lives'] if t[3] not in m.REUSED]; del f; parts=Path('stage18c/campaign/repeat-evidencerouting/parts'); parts.mkdir(parents=True,exist_ok=True); [(m.one((parts,t)),print('Independent initial repeat',i+1,'of',len(tasks),flush=True)) for i,t in enumerate(tasks)]"

In the routing suite the changed-rule case is f6/alpha 73001. The two focused look-alike cases use the q7 set at 60% agreement. The expanded panel uses q1 and q7 at 45%, 60% and 75% requested agreement, for both used seeds. Four alternate-law cases at seed 72005 are the quick checks for old-rule recall. These are diagnostic cases selected from previously measured failures. Candidate screening compares each edit separately against the fixed checkpoint. A useful safety result includes both zero false established facts and positive evidence of learned choices and useful actions. Changes that fail an existing required row do not proceed to comprehensive validation unless separately fixed and retested.


## Disclosed harness corrections

The archived routing-corroborated-tiebreak and routing-adopted-accumulated files contain earlier mixed-suite attempts. Their near rows were mislabeled branching results, because the inherited look-alike dispatcher silently substituted branching for new names. Their changed-rule and Stage XVI rows used the requested learner. The corrected-dispatch near file is the replacement for the invalid near rows.

The unscoped duplicate traces and Stage XVI files preceded correction of a missing guard call. They exercised the broad search-evidence rule. The correctly scoped adoption experiment has a distinct trace and result file.
