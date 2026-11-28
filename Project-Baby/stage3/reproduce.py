"""Measure and audit a fresh run. The destination must be new."""
import argparse
import hashlib
import json
from pathlib import Path
import time

from . import study
from . import analysis, check_effects, diagnostics, effects, regression, verify


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()


def finish(out, prior=None):
    clock,cpu=time.monotonic(),time.process_time()
    costs={}
    def measured(name,func,*args):
        wall0,cpu0=time.monotonic(),time.process_time()
        result=func(*args)
        costs[name]=dict(wall_s=time.monotonic()-wall0,cpu_s=time.process_time()-cpu0)
        return result

    receipt = measured("prior_regression",regression.run) if prior is None else prior
    study.save(out/"prior_regression.json",receipt)
    summary=measured("economic_analysis",analysis.analyze,out)
    measured("descriptive_diagnostics",diagnostics.run,out)
    measured("matched_interventions",effects.run,out)
    measured("independent_intervention_replay",check_effects.check,out)
    measured("independent_evidence_audit",verify.check,out)
    audit=json.loads((out/"audit.json").read_text(encoding="utf8"))
    if audit.get("status")!="passed" or receipt.get("status")!="passed":
        raise RuntimeError("Evidence audit did not pass")
    manifest=json.loads((out/"manifest.json").read_text(encoding="utf8"))
    performance=summary["decision"]["performance_gate"]
    decision=dict(advance=performance and not manifest["development"],
                  recommendation="infant" if performance and not manifest["development"] else "newborn",
                  development_only=manifest["development"], performance_gate=performance,
                  evidence_verified=True, checks=summary["decision"]["tests"])
    study.save(out/"decision.json",decision)
    live=json.loads((out/"live.json").read_text(encoding="utf8"))
    study.save(out/"live.json",live|dict(state="verified"))
    files={p.relative_to(out).as_posix():digest(p) for p in sorted(out.rglob("*"))
           if p.is_file() and p.name!="seal.json"}
    meters=summary["resources"].values()
    study.save(out/"seal.json",dict(status="verified",commit=manifest["commit"],artifacts=files,
          worker_cpu_s=sum(r["cpu_s"] for r in meters),worker_wall_s=sum(r["wall_s"] for r in meters),
          verification_steps=costs,postprocessing_wall_s=time.monotonic()-clock,
          postprocessing_cpu_s=time.process_time()-cpu))
    return decision


def run(out,dev):
    study.run(out,dev)
    try:
        decision=finish(out)
    except BaseException as error:
        live=json.loads((out/"live.json").read_text(encoding="utf8"))
        study.save(out/"live.json",live|dict(state="stopped",error=str(error)))
        raise
    print(json.dumps(decision,indent=2),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--dev",action="store_true")
    args=parser.parse_args()
    run(args.out.resolve(),args.dev)
