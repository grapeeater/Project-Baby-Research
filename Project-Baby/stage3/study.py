"""Bounded, paired, CPU-only Stage III measurement. One worker at a time."""
import argparse
from dataclasses import asdict
import gzip
import hashlib
import json
import os
from pathlib import Path
import pickle
import platform
import subprocess
import sys
import time
import tracemalloc

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
import psutil

from accounting import resident_bytes
from stage2.skill import binding
from stage2.study import packed
from .policy import Controller
from .world import World

ROOT = Path(__file__).resolve().parent
P = json.loads((ROOT/"protocol.json").read_text(encoding="utf8"))


def save(path, obj):
    temp = path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding="utf8")
    for attempt in range(6):
        try:
            temp.replace(path)
            return
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(.03)


def branches():
    yield "parcel", "source", "source", P["source_jobs"], None
    yield "parcel", "retention_before", "retention", P["retention_jobs"], "source"
    for domain in P["domains"]:
        for condition in P["conditions"]:
            yield domain, condition, condition, P["jobs"], "source"
        yield "parcel", "retention_"+domain, "retention", P["retention_jobs"], domain+"-switching"


def branch_key(domain, label):
    return domain+"-"+label if label in P["conditions"] else label


def worker_policy(method):
    return Controller("baby" if method == "transfer_reset" else method, P["policy_seed"])


def job(agent, ep, omit=False):
    """Only task, purchased samples, chosen outcome and own earnings enter the learner."""
    task = ep.task
    probes, outcomes, changes = [], [], []
    second_reason = None
    t = time.perf_counter_ns()
    offered, first_reason = agent.begin(task)
    decision_ns = time.perf_counter_ns()-t
    learn_ns = 0

    def observe(badge, passed):
        nonlocal learn_ns
        t = time.perf_counter_ns()
        before = agent.belief(badge)
        revisions = agent.observe(badge, passed)
        changes.append(dict(badge=badge, before=before, after=agent.belief(badge),
                            passed=passed, revisions=revisions))
        learn_ns += time.perf_counter_ns()-t

    def purchase(badge):
        passed = ep.probe(badge)
        probes.append(badge)
        outcomes.append(passed)
        observe(badge, passed)
        return passed

    if offered is not None and not omit:
        passed = purchase(offered)
        t = time.perf_counter_ns()
        second, second_reason = agent.second(task, offered, passed)
        decision_ns += time.perf_counter_ns()-t
        if second is not None:
            purchase(second)
    t = time.perf_counter_ns()
    index, route_reason = agent.route(task)
    decision_ns += time.perf_counter_ns()-t
    option = task.options[index]
    success, details = ep.execute(index)
    observe(option.badge, success)
    fee = len(probes)*task.probe_fee
    net = float(success)*task.reward-option.fee-fee
    t = time.perf_counter_ns()
    learning = agent.finish(net/task.reward)
    learn_ns += time.perf_counter_ns()-t
    return dict(public=asdict(task), route=option.badge, route_fee=option.fee, probes=probes,
                outcomes=outcomes, net=net, fee=fee, paid=fee, success=success,
                strategy=first_reason["strategy"], horizon=first_reason["horizon"],
                first_reason=first_reason, second_reason=second_reason, route_reason=route_reason,
                learning=learning, changes=changes, details=details, decision_ns=decision_ns, learn_ns=learn_ns)


def update_digest(digest, row):
    digest.update(packed([row[k] for k in ("domain","condition","job","strategy","horizon","probes",
                                          "outcomes","route","success","net")]).encode())


def opportunity(ep):
    return [asdict(ep.task), ep.probabilities, ep._correct, ep._bench]


def worker(out, seed, method, ordinal, total, dev):
    tic, cpu = time.monotonic(), time.process_time()
    proc = psutil.Process()
    name = f"{seed}-{method}"
    folder = out/"checkpoints"/name
    folder.mkdir()
    world, frozen = World(seed), binding()
    digest, opportunities = hashlib.sha256(), hashlib.sha256()
    peak = retained = rss = ckpt_bytes = decision = learn = jobs = 0
    source_digest = None
    with gzip.open(out/"traces"/(name+".jsonl.gz"), "wt", encoding="utf8", compresslevel=1) as trace, gzip.open(
            out/"ledgers"/(name+".jsonl.gz"), "wt", encoding="utf8", compresslevel=1) as ledger:
        for domain, label, condition, length, parent in branches():
            if parent is None:
                agent = worker_policy(method)
            else:
                # Only private, locally generated checkpoints from this running worker.
                with (folder/(parent+".pkl")).open("rb") as f:
                    agent = pickle.load(f)
                if method == "transfer_reset" and label in P["conditions"]:
                    agent.reset_strategy()
            for i in range(length):
                ep = world.round(domain, condition, i)
                result = job(agent, ep)
                row = dict(seed=seed, method=method, domain=domain, condition=label, job=i, **result)
                update_digest(digest, row)
                opportunities.update(packed([domain,label,i,opportunity(ep)]).encode())
                mem = resident_bytes(agent, frozen)
                peak = max(peak, mem)
                decision += result["decision_ns"]
                learn += result["learn_ns"]
                jobs += 1
                if result["decision_ns"]+result["learn_ns"] > P["job_ms"]*1e6:
                    raise TimeoutError("Decision and learning deadline exceeded")
                if mem > P["memory"]:
                    raise MemoryError("Active learned memory ceiling")
                trace.write(packed(row)+"\n")
                private = {k:row[k] for k in ("seed","method","domain","condition","job","public","route",
                    "route_fee","probes","outcomes","net","fee","success","strategy","horizon","learning",
                    "decision_ns","learn_ns")}
                private.update(q=ep.probabilities, changes=ep.change_points, target=ep.target_badge,
                       learned_bytes=mem, expected_fraction=ep.probabilities[row["route"]] -
                       (row["route_fee"]+row["fee"])/ep.task.reward)
                ledger.write(packed(private)+"\n")
                if i % 32 == 0 or i == length-1:
                    info = proc.memory_info()
                    rss = max(rss, info.rss, getattr(info,"peak_wset",0))
                    if rss > P["process_bytes"] or time.monotonic()-tic > P["worker_seconds"]:
                        raise RuntimeError("Worker resource ceiling")
                    live = {k:row[k] for k in ("seed","method","domain","condition","job","strategy","horizon",
                            "probes","outcomes","success","fee","net","learning","changes","route","second_reason")}
                    save(out/"live.json", dict(state="running", development=dev, completed_workers=ordinal,
                            total_workers=total, reason=first_small(row["first_reason"]), **live))
            if label == "source":
                source_digest = digest.hexdigest()
            checkpoint = pickle.dumps(agent, protocol=5)
            retained = max(retained, mem+sys.getsizeof(checkpoint))
            (folder/(branch_key(domain,label)+".pkl")).write_bytes(checkpoint)
            ckpt_bytes += len(checkpoint)
            del checkpoint, agent

    with (folder/"source.pkl").open("rb") as f:
        replay = pickle.load(f)
    tracemalloc.start()
    base = tracemalloc.get_traced_memory()[0]
    for i in range(12):
        job(replay, world.round("stream","switching",i))
    _, high = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    retained += high-base
    info = proc.memory_info()
    rss = max(rss, info.rss, getattr(info,"peak_wset",0))
    if retained > P["memory"] or rss > P["process_bytes"]:
        raise MemoryError("Serialized state and replay workspace bound")
    save(out/"resources"/(name+".json"),dict(seed=seed,method=method,jobs=jobs,
         behavior_digest=digest.hexdigest(),source_digest=source_digest,opportunity_digest=opportunities.hexdigest(),
         peak_learned_bytes=peak,parked_peak_bytes=retained,checkpoint_bytes=ckpt_bytes,process_peak_bytes=rss,
         replay_peak_bytes=high-base,replay_jobs=12,decision_ns=decision,learn_ns=learn,
         wall_s=time.monotonic()-tic,cpu_s=time.process_time()-cpu))


def first_small(reason):
    return {k:v for k,v in reason.items() if k in ("strategy","horizon","criterion","selected","beliefs",
            "evidence","context","selection_probability","expected_benefit","net_benefit","estimates","probe_fee")}


def run(out, dev):
    seeds = [P["development_seed"]] if dev else P["worlds"]
    out.mkdir(parents=True, exist_ok=False)
    for name in ("checkpoints","traces","ledgers","resources"):
        (out/name).mkdir()
    code = [*ROOT.glob("*.py"),ROOT/"protocol.json",*(ROOT.parent/"stage2").glob("*.py"),
            *(ROOT.parent/f for f in ("brain.py","common.py","worlds.py","accounting.py","stage3_viewer.py"))]
    hashes = {f.relative_to(ROOT.parent).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in code}
    commit = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    if not dev:
        repo_top = Path(subprocess.check_output(["git","rev-parse","--show-toplevel"],cwd=ROOT,text=True).strip())
        for f in code:
            blob = subprocess.check_output(["git","show",f"{commit}:{f.relative_to(repo_top).as_posix()}"],cwd=ROOT)
            if blob.replace(b"\r\n",b"\n") != f.read_bytes().replace(b"\r\n",b"\n"):
                raise RuntimeError("Unsealed study source: "+str(f))
    save(out/"manifest.json", dict(protocol=P, development=dev, seeds=seeds, commit=commit, source_sha256=hashes,
        python=sys.version,numpy=np.__version__,psutil=psutil.__version__,platform=platform.platform(),
        utc_started=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())))
    start = time.monotonic()
    total = len(seeds)*len(P["methods"])
    ordinal = 0
    try:
        for ix, seed in enumerate(seeds):
            methods = P["methods"]
            offset = ix % len(methods)
            for method in methods[offset:]+methods[:offset]:
                with subprocess.Popen([sys.executable,"-m","stage3.study","--worker",str(seed),method,
                        "--out",str(out),"--ordinal",str(ordinal),"--total",str(total)]+(["--dev"] if dev else []),
                        cwd=ROOT.parent,env=dict(os.environ,PYTHONHASHSEED="0")) as child:
                    try:
                        proc = psutil.Process(child.pid)
                        if os.name == "nt":
                            proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                        deadline = time.monotonic()+P["worker_seconds"]
                        while child.poll() is None:
                            if time.monotonic()>deadline or time.monotonic()-start>P["overall_minutes"]*60:
                                raise TimeoutError("Study deadline")
                            try:
                                info = proc.memory_info()
                                if max(info.rss,getattr(info,"peak_wset",0))>P["process_bytes"]:
                                    raise MemoryError("Worker process ceiling")
                            except psutil.NoSuchProcess:
                                pass
                            time.sleep(.15)
                    finally:
                        if child.poll() is None:
                            child.kill()
                        child.wait()
                    if child.returncode:
                        raise RuntimeError(f"Failed worker {seed}/{method}")
                ordinal += 1
            print(f"Completed world {ix+1}/{len(seeds)}", flush=True)
        save(out/"status.json",dict(state="complete",jobs_per_worker=sum(x[3] for x in branches()),
                                    workers=ordinal,wall_s=time.monotonic()-start))
        live = json.loads((out/"live.json").read_text(encoding="utf8"))
        save(out/"live.json",live|dict(state="measured",completed_workers=ordinal))
    except BaseException as exc:
        save(out/"status.json",dict(state="stopped",error=str(exc)))
        save(out/"live.json",dict(state="stopped",development=dev,completed_workers=ordinal,total_workers=total,error=str(exc)))
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--dev",action="store_true")
    parser.add_argument("--worker",nargs=2)
    parser.add_argument("--ordinal",type=int,default=0)
    parser.add_argument("--total",type=int,default=1)
    args = parser.parse_args()
    if args.worker:
        worker(args.out.resolve(),int(args.worker[0]),args.worker[1],args.ordinal,args.total,args.dev)
    else:
        run(args.out.resolve(),args.dev)
