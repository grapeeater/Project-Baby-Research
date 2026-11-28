"""Finite text switchboard acquisition and zero-shot planning. No GUI or services."""
import argparse
from collections import deque
import gzip
import hashlib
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
from .history_learner import HistoryLearner, bank_bytes, plan
from .history_world import HistoryWorld, training_words
from .study import ROOT, hash_file, packed, save

P=json.loads((ROOT/"history_protocol.json").read_text(encoding="utf8"))


def state_hash(model):
    return hashlib.sha256(packed(model.learned_state()).encode()).hexdigest()


def separating_pairs(board):
    # Reachability at all short lengths and at arbitrary lengths >= 5.
    # A shortest witness for a saturated bucket suffices since future outputs
    # depend on the private state, not how long it took to get there.
    def words_by_state(start,transition):
        reached={(start,0):()}
        queue=deque([(start,0)])
        while queue:
            current,length=queue.popleft()
            prefix=reached[current,length]
            for button in range(3):
                key=(transition(current,button),min(5,length+1))
                if key not in reached:
                    reached[key]=prefix+(button,)
                    queue.append(key)
        return reached
    access=words_by_state(board.start,lambda s,b:board.transitions[s][b])
    states=sorted({x for x,n in access})
    for left in states:
        for right in states:
            if left>=right or board.lights[left]!=board.lights[right]:
                continue
            histories=words_by_state((left,right),lambda st,b:tuple(board.transitions[s][b] for s in st))
            suffixes=[w for ((a,b),n),w in histories.items() if board.lights[a]!=board.lights[b]]
            candidates=[(u,v,s) for (a,n),u in access.items() if a==left
                         for (b,k),v in access.items() if b==right for s in suffixes]
            if not candidates:
                raise ValueError("Indistinguishable private states")
            def priority(triple):
                u,v,s=triple
                return (min(len(u+s),len(v+s))<=4, len(u)+len(v)+2*len(s), u,v,s)
            yield min(candidates,key=priority)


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
        nonlocal memory,rss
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
        model=timed(HistoryLearner,method,training=True)
        models.append(model)
        if method=="version":
            fixed_bytes=bank_bytes()
        meter()
        queries=[]
        remaining=P["train_cost"]
        seen=set()
        while remaining:
            w=timed(model.choose_query,menu,remaining,training=True)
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
        stamp=state_hash(model)
        boards.append(dict(queries=queries,cost=P["train_cost"]-remaining,report=model.public_report(),frozen_hash=stamp))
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


def run(out,dev):
    from .history_analysis import summarize
    seeds=P["dev"] if dev else P["official"]
    out.mkdir(parents=True,exist_ok=False)
    for name in ("runs","checkpoints"):
        (out/name).mkdir()
    repo=Path(subprocess.check_output(["git","rev-parse","--show-toplevel"],cwd=ROOT,text=True).strip())
    commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    files=[*ROOT.glob("*history*.py"),ROOT/"__init__.py",ROOT/"history_protocol.json",ROOT.parent/"accounting.py",
           ROOT/"study.py",ROOT/"protocol.json",ROOT/"learner.py",ROOT/"world.py",ROOT/"public.py",ROOT/"analysis.py",ROOT/"verify.py"]
    if not dev:
        for f in files:
            blob=subprocess.check_output(["git","show",f"{commit}:{f.relative_to(repo).as_posix()}"],cwd=ROOT)
            if blob.replace(b"\r\n",b"\n")!=f.read_bytes().replace(b"\r\n",b"\n"):
                raise ValueError("Unsealed history source "+str(f))
    save(out/"manifest.json",dict(commit=commit,seeds=seeds,development=dev,protocol=P,python=sys.version,
              numpy=np.__version__,psutil=psutil.__version__,utc=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
              source_sha256={f.relative_to(ROOT.parent).as_posix():hash_file(f) for f in files}))
    start=time.monotonic()
    try:
        for ix,seed in enumerate(seeds):
            for family in P["families"]:
                methods=P["methods"]
                for method in methods[ix%len(methods):]+methods[:ix%len(methods)]:
                    with subprocess.Popen([sys.executable,"-m","stage4.history_study","--worker",str(seed),family,method,
                              "--out",str(out)],cwd=ROOT.parent,env=dict(os.environ,PYTHONHASHSEED="0")) as child:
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
    parser.add_argument("--worker",nargs=3)
    args=parser.parse_args()
    if args.worker:
        worker(args.out.resolve(),int(args.worker[0]),*args.worker[1:])
    else:
        run(args.out.resolve(),args.dev)
