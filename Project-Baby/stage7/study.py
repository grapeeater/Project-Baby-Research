"""Finite text switchboard acquisition and zero-shot planning. No GUI or services."""
import argparse
import gzip
import json
import os
from pathlib import Path
import pickle
import subprocess
import sys
import time

for name in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[name]="1"

import numpy as np
import psutil
from accounting import resident_bytes
from stage4.history_learner import HistoryLearner, bank_bytes, plan
from stage4.history_study import separating_pairs, state_hash
from stage4.history_world import training_words
from .world import HistoryWorld
from stage4.study import hash_file, save

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
P = json.loads((ROOT/"protocol.json").read_text(encoding="utf8"))
CANDIDATES = ("consistent", "adaptive", "hybrid")


def build_model(method):
    if method in CANDIDATES:
        from .learner import Learner
        return Learner(method)
    return HistoryLearner(method)


def shared_storage(method):
    if method in CANDIDATES:
        from .learner import shared_bytes
        return shared_bytes()
    return bank_bytes() if method == "version" else 0


def worker(out,seed,family,method):
    started,cpu=time.monotonic(),time.process_time()
    proc=psutil.Process()
    tag=f"{seed}-{family}-{method}"
    world=HistoryWorld(seed,family)
    menu=training_words(P["query_length"])
    models=[]
    boards=[]
    memory=rss=train_ns=inference_ns=peak_ns=0
    fixed_bytes=0
    def meter():
        nonlocal memory,rss,fixed_bytes
        if method in CANDIDATES:
            fixed_bytes=max(fixed_bytes,shared_storage(method))
        memory=max(memory,resident_bytes(*models)+fixed_bytes)
        info=proc.memory_info()
        rss=max(rss,info.rss,getattr(info,"peak_wset",0))
        if memory>P["memory_bytes"] or rss>P["rss_bytes"]:
            raise MemoryError("History worker exceeded resource budget")
    def timed(func,*args,training=False):
        nonlocal train_ns,inference_ns,peak_ns
        t=time.perf_counter_ns()
        value=func(*args)
        elapsed=time.perf_counter_ns()-t
        if training:
            train_ns+=elapsed
        else:
            inference_ns+=elapsed
        peak_ns=max(peak_ns,elapsed)
        if elapsed>P["call_ms"]*1e6:
            raise TimeoutError("History policy call exceeded budget")
        return value

    for j,board in enumerate(world.boards):
        model=timed(build_model,method,training=True)
        models.append(model)
        fixed_bytes=shared_storage(method)
        meter()
        queries=[]
        remaining=P["train_cost"]
        seen=set()
        while remaining:
            w=timed(model.choose_query,menu,remaining,training=True)
            meter()
            if w is None:
                break
            if w not in menu or w in seen or len(w)+1>remaining:
                raise ValueError("Invalid experiment proposal")
            bit=board.read(w)
            decision=dict(model.last)
            timed(model.observe,w,bit,training=True)
            remaining-=len(w)+1
            seen.add(w)
            queries.append(dict(word=w,bit=bit,cost=len(w)+1,decision=decision))
            meter()
        # Compilation may happen on first request for frozen state. Charge that work
        # as training before opening the first held-out prediction.
        stamp=timed(state_hash,model,training=True)
        meter()
        boards.append(dict(queries=queries,cost=P["train_cost"]-remaining,report=model.public_report(),
                           stop=dict(model.last) if remaining else {"mode":"budget_exhausted"},
                           frozen_hash=stamp))
    # Save trained state BEFORE deployment; reload and resume the actual run.
    ckpt=out/"checkpoints"/(tag+".gz")
    with gzip.open(ckpt,"wb",compresslevel=2) as f:
        pickle.dump(tuple(models),f,protocol=5)
    del model,models
    with gzip.open(ckpt,"rb") as f:
        models=pickle.load(f)
    if [state_hash(m) for m in models]!=[b["frozen_hash"] for b in boards]:
        raise ValueError("Restoration changed predictive state")
    preds=[]
    for i in range(P["prediction_rounds"]):
        for j,w in enumerate(world.prediction_words(i)):
            pred=timed(models[j].predict,w)
            preds.append(dict(i=i,board=j,word=w,predicted=pred,actual=world.boards[j].read(w)))
            meter()
    goals=[]
    for i in range(P["goals"]):
        indices,target,limit=world.challenge(i)
        w=timed(plan,[models[j] for j in indices],target,limit)
        if w is not None and (len(w)>limit or any(b not in (0,1,2) for b in w)):
            raise ValueError("Invalid proposed procedure")
        actual=tuple(world.boards[j].read(w) for j in indices) if w is not None else None
        info=world.challenge_info(i)
        success=actual==target
        goals.append(dict(i=i,indices=indices,targets=target,limit=limit,word=w,actual=actual,success=success,
                          optimal=info["min_length"],shortest=success and len(w)==info["min_length"],
                          strict_joint=info["strict_joint"],random_success=info["random_success"],
                          used_fallback=info["used_fallback"]))
        meter()
    aliases=[]
    for j,board in enumerate(world.boards):
        seen={tuple(q["word"]) for q in boards[j]["queries"]}
        for u,v,s in separating_pairs(board):
            l,r=timed(models[j].predict,u+s),timed(models[j].predict,v+s)
            a,b=board.read(u+s),board.read(v+s)
            aliases.append(dict(board=j,u=u,v=v,suffix=s,left=l,right=r,want_left=a,want_right=b,
                          out_of_menu=min(len(u+s),len(v+s))>P["query_length"],
                          wholly_novel=u+s not in seen and v+s not in seen,correct=(l,r)==(a,b)))
    if [state_hash(m) for m in models]!=[b["frozen_hash"] for b in boards]:
        raise ValueError("Deployment changed learned evidence")
    meter()
    metrics=dict(accuracy=sum(p["predicted"]==p["actual"] for p in preds)/len(preds),
         joint=sum(g["success"] for g in goals)/len(goals),shortest=sum(g["shortest"] for g in goals)/len(goals),
         cost=sum(b["cost"] for b in boards)/len(boards),alias=sum(a["correct"] for a in aliases)/len(aliases) if aliases else None,
         strict_goals=sum(g["strict_joint"] for g in goals),distinct_goals=len({(g["indices"],g["targets"]) for g in goals}),
         submitted_presses=sum(len(g["word"]) for g in goals if g["word"] is not None),
         submitted_lamp_reads=sum(len(g["indices"]) for g in goals if g["word"] is not None),
         unique_query_count=sum(len(b["queries"]) for b in boards))
    resources=dict(peak_learned_bytes=memory,process_peak_bytes=rss,bank_bytes=fixed_bytes,train_ns=train_ns,
                  inference_ns=inference_ns,peak_ns=peak_ns,checkpoint_bytes=ckpt.stat().st_size,
                  cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-started)
    save(out/"runs"/(tag+".json"),dict(seed=seed,family=family,method=method,boards=boards,
              predictions=preds,goals=goals,aliases=aliases,metrics=metrics,resources=resources))


def run(out,dev,candidate):
    from .analysis import summarize

    if candidate not in CANDIDATES:
        raise ValueError("Unknown candidate")
    if not dev and P.get("official_candidate")!=candidate:
        raise ValueError("Candidate differs from the registered official choice")
    methods=[candidate,*[m for m in P["methods"] if m not in CANDIDATES]]
    if sorted(methods)!=sorted([candidate,"residual","version","suffix"]):
        raise ValueError("All three frozen controls must run exactly once per world")
    seeds=P["dev"] if dev else P["official"]
    out.mkdir(parents=True,exist_ok=False)
    for name in ("runs","checkpoints"):
        (out/name).mkdir()
    repo=Path(subprocess.check_output(["git","rev-parse","--show-toplevel"],cwd=PROJECT,text=True).strip())
    commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=PROJECT,text=True).strip()
    # Include the complete code and protocol import closure, plus the independent
    # auditor when present. New comparisons always preserve frozen Stage IV sources.
    old=PROJECT/"stage4"
    files=[*sorted(ROOT.glob("*.py")),*sorted(ROOT.glob("*.json")),PROJECT/"accounting.py",
           *[old/name for name in ("__init__.py","history_study.py","history_learner.py",
              "history_world.py","history_analysis.py","history_verify.py","verify.py","study.py",
              "learner.py","world.py","public.py","analysis.py","history_protocol.json","protocol.json",
              "combined/__init__.py","combined/__main__.py","combined/history_diagnosis.py")]]
    files += [PROJECT/"stage5"/name for name in ("__init__.py", "world.py", "protocol.json")]
    files += [PROJECT/"stage6"/name for name in ("__init__.py", "world.py", "protocol.json")]
    if not dev:
        for f in files:
            blob=subprocess.check_output(["git","show",f"{commit}:{f.relative_to(repo).as_posix()}"],cwd=repo)
            if blob.replace(b"\r\n",b"\n")!=f.read_bytes().replace(b"\r\n",b"\n"):
                raise ValueError("Unsealed study source "+str(f))
    save(out/"manifest.json",dict(commit=commit,seeds=seeds,development=dev,protocol=P,candidate=candidate,
         methods=methods,python=sys.version,numpy=np.__version__,psutil=psutil.__version__,
         utc=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
         source_sha256={f.relative_to(PROJECT).as_posix():hash_file(f) for f in files}))
    start=time.monotonic()
    try:
        for ix,seed in enumerate(seeds):
            for family in P["families"]:
                for method in methods[ix%len(methods):]+methods[:ix%len(methods)]:
                    with subprocess.Popen([sys.executable,"-m","stage7.study","--worker",str(seed),family,method,
                              "--out",str(out)],cwd=PROJECT,env=dict(os.environ,PYTHONHASHSEED="0")) as child:
                        try:
                            proc=psutil.Process(child.pid)
                            if os.name=="nt":
                                proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                            deadline=time.monotonic()+P["worker_s"]
                            while child.poll() is None:
                                if time.monotonic()>deadline or time.monotonic()-start>P["overall_minutes"]*60:
                                    raise TimeoutError("History study deadline")
                                try:
                                    if proc.memory_info().rss>P["rss_bytes"]:
                                        raise MemoryError("History process cap")
                                except psutil.NoSuchProcess:
                                    pass
                                time.sleep(.10)
                        finally:
                            if child.poll() is None:
                                child.kill()
                            child.wait()
                        if child.returncode:
                            raise RuntimeError(f"History worker failed {seed}/{family}/{method}")
            print(f"Measured history world {ix+1}/{len(seeds)}",flush=True)
        save(out/"summary.json",summarize(out))
        save(out/"status.json",dict(state="complete",wall_s=time.monotonic()-start))
    except BaseException as e:
        save(out/"status.json",dict(state="stopped",error=str(e)))
        raise


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--dev",action="store_true")
    parser.add_argument("--candidate",choices=CANDIDATES,required=False)
    parser.add_argument("--worker",nargs=3)
    args=parser.parse_args()
    if args.worker:
        worker(args.out.resolve(),int(args.worker[0]),*args.worker[1:])
    else:
        run(args.out.resolve(),args.dev,args.candidate or P.get("official_candidate",P.get("candidate","consistent")))
