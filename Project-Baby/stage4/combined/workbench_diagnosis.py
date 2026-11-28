"""Describe potential memorization in frozen transfer, using archived actions only."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
from stage4.analysis import chains, records
from stage4.study import save
from stage4.verify import read,digest


def diagnose(out):
    audit=read(out/"audit.json")
    if audit["status"]!="passed":
        raise ValueError("Requires an audited workbench")
    count=Counter()
    unique=[]
    example=None
    for seed in read(out/"manifest.json")["seeds"]:
        path=out/"traces"/f"{seed}-baby.jsonl.gz"
        if digest(path)!=audit["asset_sha256"][path.relative_to(out).as_posix()]:
            raise ValueError("Changed workbench trace")
        source_pairs=set()
        observed=set()
        scripts={}
        for r in records(path):
            if r["phase"]=="source":
                source_pairs.update(map(tuple,r["task"]["attrs"]))
                observed.update(s for station,s in chains(r))
            elif r["phase"]=="transfer":
                target,=r["task"]["goals"]
                attrs=tuple(r["task"]["attrs"][target])
                if attrs in source_pairs:
                    raise ValueError("Held-out markings previously shown")
                seq=next((s for obj,s in chains(r) if obj==target),None)
                count["transfer"]+=1
                if seq:
                    scripts[attrs]=seq
                    new=seq not in observed
                    count["new_scripts"]+=new
                    count["new_and_flawless"]+=new and r["flawless"]
            elif r["phase"]=="composition" and example is None and r["success"]:
                example=dict(seed=seed,episode=r["episode"],visible_task=r["task"],used=r["used"],
                    optimal=r["optimal"],steps=[dict(action=t["action"],source_script=t["decision"]["skill"],
                        source_evidence=t["decision"]["origin"]) for t in r["steps"]])
        unique.append(dict(seed=seed,novel_marking_pairs=len(scripts),
                           scripts_absent_from_source=sum(s not in observed for s in scripts.values())))
    return dict(counts=dict(count),per_world=unique,composition_example=example)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    save(args.destination,diagnose(args.out))
