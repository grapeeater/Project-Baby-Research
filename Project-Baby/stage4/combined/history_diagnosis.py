"""Offline explanation of failures of the frozen predictive-state learner.

Run from Project-Baby with python -m stage4.combined.history_diagnosis PANEL --output REPORT.
The product-state search is exact over all finite input words. Nothing here is
imported by the deployed models or their scorers during acquisition.
"""
import argparse
from collections import Counter, deque
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from ..history_learner import bank
from ..history_verify import restore_models
from ..history_world import HistoryWorld


def shortest_disagreement(machine, board, paid, honor_memo):
    """Breadth-first search a finite product, retaining paid-prefix identity only as needed."""
    table,labels=machine
    prefixes={word[:i] for word in paid for i in range(len(word)+1)} if honor_memo else set()
    initial=(0,board.start,() if () in prefixes else None)
    queue=deque([(initial,())])
    reached={initial}
    while queue:
        (a,b,trie),word=queue.popleft()
        learned=paid[trie] if honor_memo and trie in paid else labels[a]
        if learned!=board.lights[b]:
            return dict(word=list(word),predicted=int(learned),observed=int(board.lights[b]))
        for button in (0,1,2):
            nxt=trie+(button,) if trie is not None else None
            if nxt not in prefixes:
                nxt=None
            pair=(table[a][button],board.transitions[b][button],nxt)
            if pair not in reached:
                reached.add(pair)
                queue.append((pair,word+(button,)))
    return None


def machine_bit(machine,word):
    q=0
    for b in word:
        q=machine[0][q][b]
    return machine[1][q]


def survivors(paid):
    tables,labels,size,answers,lookup,priors=bank()
    compatible=np.ones(len(size),dtype=bool)
    for word,outcome in paid.items():
        compatible &= answers[lookup[word]]==outcome
    return np.flatnonzero(compatible)


def admissible_answers(indices,word):
    tables,labels,size,answers,lookup,priors=bank()
    if word in lookup:
        outcomes=answers[lookup[word],indices]
    else:
        x=np.zeros(len(indices),dtype=np.uint8)
        for b in word:
            x=tables[indices,x,b]
        outcomes=labels[indices,x]
    return list(map(int,np.bincount(outcomes,minlength=2)))


def board_result(model,board,maximum):
    machine,paid=model.hypothesis,model.obs
    raw=shortest_disagreement(machine,board,paid,False)
    deployed=shortest_disagreement(machine,board,paid,True)
    compatible=survivors(paid)
    if not len(compatible):
        raise ValueError("Acquired labels exclude the generating finite-machine class")
    paid_mismatch=[w for w,b in paid.items() if machine_bit(machine,w)!=b]
    for witness in (raw,deployed):
        if witness is None:
            continue
        word=tuple(witness["word"])
        witness.update(was_bought=word in paid,query_menu_permitted=len(word)<=maximum,
                       admitted_answers=admissible_answers(compatible,word))
    return dict(paid=len(paid),spent=sum(1+len(w) for w in paid),model_states=len(machine[1]),
                paid_predictions_contradicted=[list(w) for w in paid_mismatch],
                grammar_survivors=len(compatible),raw_counterexample=raw,
                uncovered_counterexample=deployed)


def diagnose(out):
    out=Path(out)
    manifest=json.loads((out/"manifest.json").read_text(encoding="utf8"))
    dev=manifest["development"]
    audit_file=out/"audit.json"
    audit=json.loads(audit_file.read_text(encoding="utf8")) if audit_file.exists() else None
    if not dev and (audit is None or audit["status"]!="passed"):
        raise ValueError("Formal diagnostic requires passed sealed evidence audit")
    records,groups=[],{}
    for family in manifest["protocol"]["families"]:
        group=Counter()
        for seed in manifest["seeds"]:
            world=HistoryWorld(seed,family)
            basename=f"{seed}-{family}-residual"
            checkpoint=out/"checkpoints"/(basename+".gz")
            run=out/"runs"/(basename+".json")
            if audit is not None:
                for file in (checkpoint,run):
                    expected=audit["programs_and_evaluations_sha256"][file.relative_to(out).as_posix()]
                    if sha256(file.read_bytes()).hexdigest()!=expected:
                        raise ValueError("Diagnostic input differs from the audited file")
            logs=json.loads(run.read_text(encoding="utf8"))
            for idx,(model,board,trace) in enumerate(zip(restore_models(checkpoint),world.boards,logs["boards"],strict=True)):
                if model.obs!={tuple(q["word"]):q["bit"] for q in trace["queries"]}:
                    raise ValueError("Checkpoint and paid query sequence disagree")
                r=board_result(model,board,manifest["protocol"]["query_length"])
                r.update(seed=seed,family=family,board=idx)
                records.append(r)
                missed=r["uncovered_counterexample"]
                group.update(boards=1,compiled_exact=int(r["raw_counterexample"] is None),
                      deployed_exact=int(missed is None),unidentified=int(r["grammar_survivors"]>1),
                      evidence_conflicts=int(bool(r["paid_predictions_contradicted"])),
                      shortest_raw_masked=int(bool(r["raw_counterexample"] and r["raw_counterexample"]["was_bought"])),
                      unique_but_inexact=int(missed is not None and r["grammar_survivors"]==1),
                      within_menu_but_unbought=int(bool(missed and missed["query_menu_permitted"])),
                      determined_witness=int(bool(missed and min(missed["admitted_answers"])==0)),
                      ambiguous_witness=int(bool(missed and min(missed["admitted_answers"])>0)))
        groups[family]=dict(group)
    return dict(frozen_commit=manifest["commit"],development=dev,
                method="Post hoc product-state equivalence, with and without the deployed cache of exact paid outcomes. Grammar ambiguity is conditioned on all canonical reachable minimal deterministic ternary-input binary-output machines of one to three states. A short unbought witness need not have been discoverable under the remaining budget. Multiple compatible machines need not disagree on that witness.",
                groups=groups,boards=records)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("panel",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    report=diagnose(args.panel)
    if args.output:
        args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print(json.dumps(report["groups"],indent=2))
