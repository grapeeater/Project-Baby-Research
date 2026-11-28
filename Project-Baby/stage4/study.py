"""Paired text-only study. Run from Project-Baby with python -m stage4.study."""
import argparse
from copy import deepcopy
from dataclasses import asdict
import gzip
import hashlib
import json
import os
from pathlib import Path
import pickle
import subprocess
import sys
import time
import psutil

from accounting import resident_bytes
from .learner import Controller
from .public import goal_reached
from .world import World, oracle_distance

ROOT = Path(__file__).resolve().parent
P = json.loads((ROOT / "protocol.json").read_text(encoding="utf8"))


def packed(value):
    return json.dumps(value, sort_keys=True, separators=(",",":"), allow_nan=False)


def save(path, value):
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_bytes((json.dumps(value, indent=2, allow_nan=False)+"\n").encode())
    temp.replace(path)


def hash_file(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def fingerprint(agent):
    return hashlib.sha256(pickle.dumps(agent.learned_state(),protocol=5)).hexdigest()


def episode(agent, world, seed, method, phase, gen, i, budget, learn):
    env=world.episode(gen,i)
    task=env.task
    initial=tuple(env.state)
    optimum=oracle_distance(env)
    start=time.perf_counter_ns()
    agent.start(task)
    decision_ns=time.perf_counter_ns()-start
    update_ns=0
    peak_ns=decision_ns
    steps=[]
    for remaining in range(budget,0,-1):
        before=tuple(env.state)
        if goal_reached(task,before):
            break
        start=time.perf_counter_ns()
        action=agent.choose(task,before,remaining)
        elapsed=time.perf_counter_ns()-start
        decision_ns+=elapsed
        peak_ns=max(peak_ns,elapsed)
        if action is None:
            break
        decision=deepcopy(agent.last)
        after=tuple(env.step(action))
        start=time.perf_counter_ns()
        agent.observe(task,before,action,after,learn)
        elapsed=time.perf_counter_ns()-start
        update_ns+=elapsed
        peak_ns=max(peak_ns,elapsed)
        steps.append(dict(before=before,action=action,after=after,decision=decision,
                          update=deepcopy(agent.last_update)))
    used=len(steps)
    success=goal_reached(task,env.state)
    if success and used<optimum:
        raise ValueError("Reference optimum violated")
    return dict(seed=seed,method=method,phase=phase,gen=gen,episode=i,learn=learn,budget=budget,
                task=asdict(task),initial=initial,steps=steps,success=success,optimal=optimum,used=used,
                flawless=success and used==optimum,score=float(success)-used/(2*budget),
                decision_ns=decision_ns,update_ns=update_ns,peak_ns=peak_ns)


def worker(out, seed, method):
    proc=psutil.Process()
    world=World(seed)
    name=f"{seed}-{method}"
    directory=out/"checkpoints"/name
    directory.mkdir()
    t0=time.monotonic()
    cpu0=time.process_time()
    peak=resident=interactions=decisions=updates=0
    reports={}
    with gzip.open(out/"traces"/(name+".jsonl.gz"),"wt",encoding="utf8",compresslevel=2) as trace:
        for phase,gen,n,budget,parent,learn in P["phases"]:
            if parent is None:
                agent=Controller(method)
            else:
                with (directory/(parent+".pkl")).open("rb") as f:
                    agent=pickle.load(f)
            initial=fingerprint(agent)
            for i in range(n):
                row=episode(agent,world,seed,method,phase,gen,i,budget,learn)
                if row["peak_ns"]>P["knobs"]["decision_ms"]*1e6:
                    raise TimeoutError("Action or update exceeded latency cap")
                if not learn and fingerprint(agent)!=initial:
                    raise ValueError("Persistent knowledge changed during frozen transfer")
                resident=max(resident,resident_bytes(agent))
                peak=max(peak,getattr(proc.memory_info(),"peak_wset",0),proc.memory_info().rss)
                if resident>P["knobs"]["memory_bytes"] or peak>P["knobs"]["process_bytes"]:
                    raise MemoryError("Worker exceeded resource cap")
                interactions+=row["used"]
                decisions+=row["decision_ns"]
                updates+=row["update_ns"]
                trace.write(packed(row)+"\n")
            snapshot=pickle.dumps(agent,protocol=5)
            if resident+len(snapshot)>P["knobs"]["memory_bytes"]:
                raise MemoryError("State and checkpoint exceeded cap")
            (directory/(phase+".pkl")).write_bytes(snapshot)
            reports[phase]=dict(initial_hash=initial,final_hash=fingerprint(agent),report=agent.public_report(),
                                checkpoint_bytes=len(snapshot))
            del snapshot,agent
    save(out/"resources"/(name+".json"),dict(seed=seed,method=method,peak_learned_bytes=resident,
        process_peak_bytes=peak,interactions=interactions,decision_ns=decisions,update_ns=updates,
        wall_s=time.monotonic()-t0,cpu_s=time.process_time()-cpu0,branches=reports))


def run(out,dev,quick=False):
    from .analysis import summarize
    seeds=P["dev"][:1] if quick else P["dev"] if dev else P["official"]
    if quick and not dev:
        raise ValueError("Quick calibration is development only")
    out.mkdir(parents=True,exist_ok=False)
    for name in ("traces","resources","checkpoints"):
        (out/name).mkdir()
    repo=Path(subprocess.check_output(["git","rev-parse","--show-toplevel"],cwd=ROOT,text=True).strip())
    commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    files=[f for f in ROOT.glob("*.py") if "history" not in f.name]+[ROOT/"protocol.json",ROOT.parent/"accounting.py"]
    hashes={f.relative_to(ROOT.parent).as_posix():hash_file(f) for f in files}
    if not dev:
        for f in files:
            blob=subprocess.check_output(["git","show",f"{commit}:{f.relative_to(repo).as_posix()}"],cwd=ROOT)
            if hashlib.sha256(blob.replace(b"\r\n",b"\n")).digest()!=hashlib.sha256(f.read_bytes().replace(b"\r\n",b"\n")).digest():
                raise ValueError("Unsealed source: "+str(f))
    save(out/"manifest.json",dict(commit=commit,protocol=P,seeds=seeds,development=dev,source_sha256=hashes,
         python=sys.version,psutil=psutil.__version__,utc=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())))
    start=time.monotonic()
    try:
        for k,seed in enumerate(seeds):
            methods=P["methods"]
            for m in methods[k%len(methods):]+methods[:k%len(methods)]:
                env=dict(os.environ,PYTHONHASHSEED="0",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1")
                with subprocess.Popen([sys.executable,"-m","stage4.study","--worker",str(seed),m,
                           "--out",str(out)],cwd=ROOT.parent,env=env) as child:
                    try:
                        proc=psutil.Process(child.pid)
                        if os.name=="nt":
                            proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                        deadline=time.monotonic()+P["knobs"]["worker_s"]
                        while child.poll() is None:
                            if time.monotonic()>deadline or time.monotonic()-start>60*P["knobs"]["overall_minutes"]:
                                raise TimeoutError("Local study deadline")
                            try:
                                if proc.memory_info().rss>P["knobs"]["process_bytes"]:
                                    raise MemoryError("Worker RSS limit")
                            except psutil.NoSuchProcess:
                                pass
                            time.sleep(.09)
                    finally:
                        if child.poll() is None:
                            child.kill()
                        child.wait()
                    if child.returncode:
                        raise RuntimeError(f"Worker failed {seed}/{m}")
            print(f"Completed paired world {k+1}/{len(seeds)}",flush=True)
        save(out/"summary.json",summarize(out))
        save(out/"status.json",dict(state="complete",wall_s=time.monotonic()-start))
    except BaseException as error:
        save(out/"status.json",dict(state="stopped",error=str(error)))
        raise


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--dev",action="store_true")
    parser.add_argument("--quick",action="store_true")
    parser.add_argument("--worker",nargs=2)
    args=parser.parse_args()
    if args.worker:
        worker(args.out.resolve(),int(args.worker[0]),args.worker[1])
    else:
        run(args.out.resolve(),args.dev,args.quick)
