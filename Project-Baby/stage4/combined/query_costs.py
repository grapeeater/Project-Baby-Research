"""Conditional identifiability and costs on the original, audited query histories."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from ..history_learner import bank
from ..verify import digest, read
from .history_diagnosis import admissible_answers


def run(out):
    audit=read(out/"audit.json")
    if audit["status"]!="passed":
        raise ValueError("Diagnosis requires verified choices and endpoint outcomes")
    manifest=read(out/"manifest.json")
    tables,_,_,answer,words,_=bank()
    counts,examples={},{}
    for family in manifest["protocol"]["families"]:
        totals=Counter()
        for seed in manifest["seeds"]:
            pair={}
            for method in ("residual","version"):
                key=f"runs/{seed}-{family}-{method}.json"
                if digest(out/key)!=audit["programs_and_evaluations_sha256"][key]:
                    raise ValueError("Study evidence changed")
                pair[method]=read(out/key)
            totals["conventional_actual_cost"]+=sum(b["cost"] for b in pair["version"]["boards"])
            for j,source in enumerate(pair["residual"]["boards"]):
                survivors=np.arange(len(tables))
                first_unique=None
                cost=0
                for q in source["queries"]:
                    cost+=q["cost"]
                    observed=answer[words[tuple(q["word"])],survivors]
                    survivors=survivors[observed==q["bit"]]
                    if first_unique is None and len(survivors)==1:
                        first_unique=cost
                if not len(survivors) or cost!=source["cost"]:
                    raise ValueError("Grammar or measured cost contradicts observations")
                totals.update(boards=1,baby_actual_cost=cost,queries=len(source["queries"]))
                if first_unique is not None:
                    totals.update(identified=1,spent_after_identification=cost-first_unique,
                                  boards_paying_after_identification=int(cost>first_unique))
                for r in pair["residual"]["predictions"]:
                    if r["board"]!=j:
                        continue
                    support=admissible_answers(survivors,tuple(r["word"]))
                    if not support[r["actual"]]:
                        raise ValueError("True physics excluded by consistent grammar")
                    unanimous=0 in support
                    totals.update(all_predictions=1,unanimous_predictions=int(unanimous))
                    if r["predicted"]!=r["actual"]:
                        kind="wrong_despite_unanimity" if unanimous else "wrong_with_unresolved_evidence"
                        totals[kind]+=1
                        examples.setdefault(family+"_"+kind,
                            dict(seed=seed,board=j,word=r["word"],predicted=r["predicted"],actual=r["actual"],
                                 baby_training_cost=cost,consistent_machines=len(survivors),
                                 predicting_zero=support[0],predicting_one=support[1]))
        counts[family]=dict(totals)
    return dict(history_audit_sha256=digest(out/"audit.json"),grammar_size=len(tables),counts=counts,examples=examples,
                interpretation="Post-evaluation. Every grammar hypothesis agrees with every paid training result on that board. Unanimity indicates a determinate prediction conditional on the comparator's one-to-three-state model class. An ambiguous prediction supports both possible outcomes. Extra cost starts after the first unique surviving finite machine. No new training or environmental interactions.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("panel",type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    result=run(args.panel)
    args.output.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(json.dumps(result["counts"],indent=2))
