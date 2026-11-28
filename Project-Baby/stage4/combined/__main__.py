"""Combine verified developmental results and check all artifact fingerprints."""
import argparse
import hashlib
import json
from pathlib import Path
from stage4.study import ROOT, save


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def collect(workbench,history):
    records={}
    for tag,folder in (("workbench",workbench),("history",history)):
        manifest=read(folder/"manifest.json")
        audit=read(folder/"audit.json")
        if audit["status"]!="passed" or manifest["development"]:
            raise ValueError("Advancement requires a verified formal experiment")
        if sha(folder/"summary.json")!=audit["summary_sha256"]:
            raise ValueError("Audited summary changed")
        listed=audit["asset_sha256"] if tag=="workbench" else audit["programs_and_evaluations_sha256"]
        for name,expected in listed.items():
            if sha(folder/name)!=expected:
                raise ValueError("Audited artifact changed: "+name)
        records[tag]=dict(freeze=manifest["commit"],audit_sha256=sha(folder/"audit.json"),
                          files={p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob("*")) if p.is_file()})
    ws=read(workbench/"summary.json")
    hs=read(history/"summary.json")
    if read(ROOT/"prior_regression.json")["status"]!="passed":
        raise ValueError("Baseline regression failed")
    baseline_peaks=[]
    for base,pattern in ((ROOT.parent,"*-baby-*"),(ROOT.parent/"stage2","*-baby"),(ROOT.parent/"stage3","*-baby")):
        meters=list((base/"results"/"official"/"resources").glob(pattern+".json"))
        if not meters:
            raise ValueError("Missing baseline resource measurements")
        baseline_peaks.append(max(read(p)["peak_learned_bytes"] for p in meters))
    workpeak=max(read(f)["peak_learned_bytes"] for f in (workbench/"resources").glob("*-baby.json"))
    histpeak=max(v["residual"]["max_bytes"] for v in hs["groups"].values())
    cumulative=sum(baseline_peaks)+workpeak+histpeak
    transfer_requirements={k:v for k,v in ws["gates"].items() if k!="material_advantage"}
    resources=cumulative<=16_000_000
    advance=(ws["performance_pass"] or all(transfer_requirements.values()) and hs["performance_pass"]) and resources
    return dict(advance=advance,disposition="infant" if advance else "newborn",workbench=ws["gates"],
                predictive_state=hs["gates"],prior_regression="passed",combined_active_memory_bound=cumulative,
                memory_components=dict(earlier_stage_peaks=baseline_peaks,workbench=workpeak,three_predictors=histpeak),
                memory_ceiling=16_000_000,artifacts=records)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workbench",type=Path,required=True)
    p.add_argument("--history",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=collect(args.workbench,args.history)
    save(args.out,result)
    print(result["disposition"])
