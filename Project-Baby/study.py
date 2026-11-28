"""Run new bounded experiments. Existing evidence directories are never overwritten."""
import argparse
import hashlib
import json
import os
import platform
import random
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import psutil
from analysis_results import summarize
from qualification import qualify

ROOT = Path(__file__).resolve().parent


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False),encoding='utf-8')


def source_gate(out, seeds):
    scores = []
    for seed in seeds:
        rows = [json.loads(s) for s in (out/'episodes'/f'{seed}-baby-source.jsonl').read_text().splitlines()]
        group = defaultdict(list)
        for row in rows:
            group[row['stage']].append(row)
        def fraction(samples, predicate):
            if not samples:
                raise ValueError('qualification stratum missing')
            return sum(map(predicate,samples))/len(samples)
        def feasible_rate(stage):
            return fraction([r for r in group[stage] if r['oracle_feasible']],lambda r:r['success'] is True)
        increase = feasible_rate('lesson384') - feasible_rate('cold')
        learned = feasible_rate('parcel')
        ambiguous = fraction([r for r in group['parcel'] if not r['oracle_feasible']],lambda r:r['success'] is None)
        false = fraction([r for r in group['parcel'] if r['claimed']],lambda r:r['success'] is not True)
        scores.append(dict(seed=seed,source_gain=increase,parcel_feasible_rate=learned,
                   impossible_abstention_rate=ambiguous,failed_claim_rate=false,
                   passed=increase>=.20 and learned>=.90 and ambiguous>=.95 and false<=.01))
    return scores


def run_worker(out, seed, method, phase, protocol, overall_deadline):
    log = out/'logs'/f'{seed}-{method}-{phase}.log'
    env = os.environ.copy()
    env.update(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
               PYTHONHASHSEED='0', PYTHONUTF8='1')
    cmd = [sys.executable,str(ROOT/'worker.py'),str(out),str(seed),method,phase]
    with log.open('w',encoding='utf-8') as stream:
        process = subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
        child = psutil.Process(process.pid)
        try:
            if os.name=='nt':
                child.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
            deadline = min(overall_deadline,time.monotonic()+protocol['worker_seconds'])
            while process.poll() is None:
                if time.monotonic()>deadline:
                    raise TimeoutError(f'{method} {phase} {seed} exceeded wall budget')
                try:
                    info = child.memory_info()
                    if max(info.rss,getattr(info,'peak_wset',0))>protocol['rss_bytes']:
                        raise MemoryError(f'{method} {phase} {seed} process ceiling')
                except psutil.NoSuchProcess:
                    break
                time.sleep(.12)
        finally:
            if process.poll() is None:
                process.kill()
            process.wait()
        if process.returncode:
            raise RuntimeError(f'{method} {phase} {seed} failed. See {log}')


def discover_equal(out, seeds, methods, part):
    for seed in seeds:
        docs = [json.loads((out/'resources'/f'{seed}-{m}-{part}.json').read_text()) for m in methods]
        fields = ('discovery_digest','discovery_actions','discovery_probe_fee','discovery_failures','discovery_resets')
        if len({tuple(d[k] for k in fields) for d in docs}) != 1:
            raise AssertionError(f'unmatched experience: {seed}/{part}')


def run(out, dev):
    protocol = json.loads((ROOT/'protocol.json').read_text(encoding='utf-8'))
    seeds = [protocol['development_seed']] if dev else protocol['official_seeds']
    out.mkdir(parents=True,exist_ok=False)
    (out/'logs').mkdir()
    revision = subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True)
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    import importlib.metadata as packages
    manifest=dict(source_commit=revision.stdout.strip(),start_utc=datetime.now(timezone.utc).isoformat(),
                  protocol=protocol,development=dev,seeds=seeds,python=sys.version,
                  executable=sys.executable,platform=platform.platform(),logical_cores=psutil.cpu_count(),
                  ram_bytes=psutil.virtual_memory().total,packages={k:packages.version(k) for k in ('torch','psutil')},
                  files={p.name:digest(p) for p in [*ROOT.glob('*.py'),ROOT/'protocol.json']})
    save(out/'manifest.json',manifest)
    deadline=time.monotonic()+protocol['job_minutes']*60
    evidence = {}
    try:
        for phase, splits in [('source',('train','parcel')),('transfer',('parser','drift'))]:
            for split in splits:
                evidence[split] = qualify(split,seeds)
                save(out/'qualification.json',evidence)
                print(f'{split} exact: {evidence[split]["decisions"]} checked decisions',flush=True)
            for i,seed in enumerate(seeds):
                # Balance fixed order position by world; never time two arms concurrently.
                methods=protocol['methods']
                order=methods[i%len(methods):]+methods[:i%len(methods)]
                if phase=='transfer':
                    order=list(reversed(order))
                for method in order:
                    run_worker(out,seed,method,phase,protocol,deadline)
                print(f'{phase}: completed world {i+1}/{len(seeds)}',flush=True)
            discover_equal(out,seeds,methods,phase)
            if phase=='source':
                evidence['parcel_learning_gate'] = source_gate(out,seeds)
                save(out/'qualification.json',evidence)
                if not all(r['passed'] for r in evidence['parcel_learning_gate']):
                    raise RuntimeError('source learning gate failed; transfer stopped')
        summary=summarize(out,protocol|{'official_seeds':seeds},evidence)
        save(out/'summary.json',summary)
        save(out/'status.json',{'state':'complete','finished_utc':datetime.now(timezone.utc).isoformat()})
    except BaseException as exc:
        save(out/'status.json',{'state':'stopped','reason':str(exc),'type':type(exc).__name__})
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True,help='new evidence directory')
    parser.add_argument('--development',action='store_true',help='use only the disclosed development seed')
    args=parser.parse_args()
    run(args.out.resolve(),args.development)
