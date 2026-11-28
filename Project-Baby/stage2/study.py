"""Local bounded learner and experiment driver. Run with python -m stage2.study."""
import argparse
from copy import deepcopy
from dataclasses import asdict
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import pickle
import platform
import subprocess
import sys
import time
import tracemalloc

import psutil

from accounting import resident_bytes
from .policy import Policy
from .skill import binding
from .world import World

ROOT = Path(__file__).resolve().parent
P = json.loads((ROOT/'protocol.json').read_text(encoding='utf8'))


def save(path, value):
    temp = path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value, indent=2, allow_nan=False),encoding='utf8')
    temp.replace(path)


def packed(value):
    return json.dumps(value,separators=(',',':'),allow_nan=False)


def job(policy, ep, omit=None):
    """No private episode fields enter any policy call. omit is for evaluator forks."""
    task = ep.task
    t=time.perf_counter_ns()
    requested, why = policy.begin(task)
    begin_ns = time.perf_counter_ns()-t
    probe = None if omit=='investigation' else requested
    outcome = None
    tested_before = tested_after = None
    changes = []
    updates_ns = 0
    if probe is not None:
        tested_before = policy.belief(probe)
        outcome=ep.probe(probe)
        t=time.perf_counter_ns()
        changes=policy.observe(probe,outcome)
        updates_ns += time.perf_counter_ns()-t
        tested_after=policy.belief(probe)
    t=time.perf_counter_ns()
    index, decision=policy.route(task)
    route_ns=time.perf_counter_ns()-t
    option=task.options[index]
    success, details=ep.execute(index)
    pre=policy.belief(option.badge)
    revisions=[]
    if omit!='production':
        t=time.perf_counter_ns()
        revisions=policy.observe(option.badge,success)
        updates_ns += time.perf_counter_ns()-t
    post=policy.belief(option.badge)
    fee=task.probe_fee if probe is not None else 0.
    gross=float(success)*task.reward
    net=gross-option.fee-fee
    return dict(probe=probe,probe_pass=outcome,why=why,decision=decision,index=index,
                probe_before=tested_before,probe_after=tested_after,changes=changes,
                pre=pre,post=post,revisions=revisions,success=success,details=details,
                probe_fee=fee,route_fee=option.fee,gross=gross,net=net,
                begin_ns=begin_ns,route_ns=route_ns,updates_ns=updates_ns)


def events(seed,method,domain,scenario,i,ep,r,mem):
    base=dict(seed=seed,method=method,domain=domain,scenario=scenario,episode=i,
              stage='source' if scenario=='source' else 'online', goal='dispatch correctly at net benefit',
              observation=asdict(ep.task),learned_bytes=mem)
    yield dict(**base,kind='investigation',action='probe '+r['probe'] if r['probe'] else 'skip probe',
               reason=r['why'],change=r['changes'],success=None,
               outcome=dict(fee=r['probe_fee'],passed=r['probe_pass'],belief_before=r['probe_before'],
                            belief_after=r['probe_after'],ended=False))
    yield dict(**base,kind='production',action='route '+ep.task.options[r['index']].badge,
               reason=r['decision'],change=r['revisions'],success=r['success'],
               outcome=dict(**r['details'],fee=r['route_fee'],success=r['success'],reward=r['gross'],
                            net=r['net'],belief_before=r['pre'],belief_after=r['post'],ended=True))


def scored(seed,method,domain,scenario,i,ep,r,mem):
    task=ep.task
    opts=task.options
    badge=opts[r['index']].badge
    target=ep.target_badge
    fallback=next(o.badge for o in opts if o.badge!=target)
    return dict(seed=seed,method=method,domain=domain,scenario=scenario,i=i,
                options=[asdict(o) for o in opts],probe_price=task.probe_fee,reward=task.reward,
                q=ep.probabilities,target=target,other=fallback,sentinel=ep.sentinel,
                changes=list(ep.change_points),pred=r['why']['beliefs'],probe=r['probe'],
                probe_pass=r['probe_pass'],probe_fee=r['probe_fee'],badge=badge,
                route_fee=r['route_fee'],success=r['success'],net=r['net'],
                p_before=r['pre'],p_after=r['post'],begin_ns=r['begin_ns'],route_ns=r['route_ns'],
                update_ns=r['updates_ns'],bytes=mem)


def demo(seed=117):
    world=World(seed)
    agent=Policy('baby',P['policy_seed'])
    skill=binding()
    for domain,case,length in [('parcel','source',P['source_jobs']),('stream','recurrence',P['jobs'])]:
        for i in range(length):
            ep=world.round(domain,case,i)
            result=job(agent,ep)
            yield from events(seed,'baby',domain,case,i,ep,result,resident_bytes(agent,skill))


def worker(out,seed,method):
    timer=time.monotonic()
    cpu=time.process_time()
    process=psutil.Process()
    name=f'{seed}-{method}'
    with gzip.open(out/'traces'/(name+'.jsonl.gz'),'wt',encoding='utf8',compresslevel=2) as trace, gzip.open(
            out/'ledgers'/(name+'.jsonl.gz'),'wt',encoding='utf8',compresslevel=2) as ledger:
        world=World(seed)
        policy=Policy('baby' if method=='baby_reset' else method,P['policy_seed'])
        frozen_skill=binding()
        peak=0
        peak_rss=0
        digest=hashlib.sha256()
        digest_source=None
        snapshots={}
        measure_ns=0
        def run_branch(agent,domain,scenario,count):
            nonlocal peak,peak_rss,measure_ns
            for i in range(count):
                ep=world.round(domain,scenario,i)
                result=job(agent,ep)
                if result['begin_ns']+result['route_ns']+result['updates_ns']>P['cap_job_ms']*1e6:
                    raise TimeoutError('policy decision deadline')
                start=time.perf_counter_ns()
                mem=resident_bytes(agent,frozen_skill)
                info=process.memory_info()
                peak_rss=max(peak_rss,info.rss,getattr(info,'peak_wset',0))
                peak=max(peak,mem)
                measure_ns+=time.perf_counter_ns()-start
                if mem>P['cap_learned_bytes'] or peak_rss>P['cap_process_bytes']:
                    raise MemoryError('resource ceiling')
                if time.monotonic()-timer>P['worker_seconds']:
                    raise TimeoutError('worker deadline')
                for event in events(seed,method,domain,scenario,i,ep,result,mem):
                    trace.write(packed(event)+'\n')
                row=scored(seed,method,domain,scenario,i,ep,result,mem)
                ledger.write(packed(row)+'\n')
                digest.update(packed([domain,scenario,i,row['probe'],row['probe_pass'],row['badge'],
                                      row['success'],row['net']]).encode())
        run_branch(policy,'parcel','source',P['source_jobs'])
        digest_source=digest.hexdigest()
        snapshots['source']=pickle.dumps(policy,protocol=5)
        source_meta=policy.meta()
        for dom in P['domains']:
            for case in P['conditions']:
                agent=deepcopy(policy)
                if method=='baby_reset':
                    agent.reset_meta()
                run_branch(agent,dom,case,P['jobs'])
                snapshots[dom+'/'+case]=pickle.dumps(agent,protocol=5)
        # Isolated allocation replay, outside timed decision data.
        replay=deepcopy(policy)
        tracemalloc.start()
        base=tracemalloc.get_traced_memory()[0]
        for i in range(12):
            job(replay,world.round('stream','noisy',i))
        current,high=tracemalloc.get_traced_memory()
        tracemalloc.stop()
    checkpoint=out/'checkpoints'/(name+'.pkl')
    checkpoint.write_bytes(pickle.dumps(snapshots,protocol=5))
    save(out/'resources'/(name+'.json'),dict(seed=seed,method=method,peak_learned_bytes=peak,
        process_peak_bytes=max(peak_rss,getattr(process.memory_info(),'peak_wset',0)),
        replay_peak_bytes=high-base,replay_released_bytes=high-current,checkpoint_bytes=checkpoint.stat().st_size,
        source_meta=source_meta,source_digest=digest_source,behavior_digest=digest.hexdigest(),
        measure_ns=measure_ns,wall_s=time.monotonic()-timer,cpu_s=time.process_time()-cpu))


def run(out,dev):
    from .analysis import summarize
    seeds=[P['development_seed']] if dev else P['worlds']
    out.mkdir(parents=True,exist_ok=False)
    for f in ('checkpoints','traces','ledgers','resources'):
        (out/f).mkdir()
    files=[*ROOT.glob('*.py'),ROOT/'protocol.json',*(ROOT.parent/n for n in
           ('brain.py','common.py','worlds.py','accounting.py','viewer.py','stage2_viewer.py'))]
    manifest=dict(protocol=P,seeds=seeds,development=dev,python=sys.version,platform=platform.platform(),
         utc_started=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
         commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
         source_sha256={p.relative_to(ROOT.parent).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    save(out/'manifest.json',manifest)
    start=time.monotonic()
    try:
        for n,seed in enumerate(seeds):
            m=P['methods']; offset=n%len(m)
            for method in m[offset:]+m[:offset]:
                with subprocess.Popen([sys.executable,'-m','stage2.study','--worker',str(seed),method,
                        '--out',str(out)],cwd=ROOT.parent,env=dict(os.environ,PYTHONHASHSEED='0')) as child:
                    try:
                        monitor=psutil.Process(child.pid)
                        if os.name=='nt':
                            monitor.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                        deadline=time.monotonic()+P['worker_seconds']
                        while child.poll() is None:
                            if time.monotonic()>deadline or time.monotonic()-start>P['overall_minutes']*60:
                                raise TimeoutError('experiment deadline')
                            try:
                                info=monitor.memory_info()
                                if max(info.rss,getattr(info,'peak_wset',0))>P['cap_process_bytes']:
                                    raise MemoryError('process ceiling')
                            except psutil.NoSuchProcess:
                                pass
                            time.sleep(.15)
                    finally:
                        if child.poll() is None:
                            child.kill()
                        child.wait()
                    if child.returncode:
                        raise RuntimeError(f'worker failed {seed}/{method}')
            print(f'Completed world {n+1}/{len(seeds)}',flush=True)
        save(out/'summary.json',summarize(out))
        save(out/'status.json',dict(state='complete',wall_s=time.monotonic()-start))
    except BaseException as exc:
        save(out/'status.json',dict(state='stopped',error=str(exc)))
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dev',action='store_true')
    parser.add_argument('--worker',nargs=2,metavar=('SEED','METHOD'))
    args=parser.parse_args()
    if args.worker:
        worker(args.out.resolve(),int(args.worker[0]),args.worker[1])
    else:
        run(args.out.resolve(),args.dev)
