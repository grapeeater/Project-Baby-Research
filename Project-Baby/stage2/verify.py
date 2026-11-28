"""Post-run economic audit, choice replay and registered single-update interventions."""
import argparse
import ast
from collections import Counter, defaultdict
from copy import deepcopy
import gzip
import hashlib
import io
import json
from math import isclose
from pathlib import Path
import random
import pickle
from statistics import mean
import time
from accounting import resident_bytes

from .policy import Policy
from .study import ROOT, job, packed, save
from .world import World


def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_archives(out):
    """Verify each restored source and each branch's final public prediction."""
    from collections import OrderedDict
    from .policy import Evidence
    allowed={('stage2.policy','Policy'):Policy,('stage2.policy','Evidence'):Evidence,
             ('random','Random'):random.Random,('collections','OrderedDict'):OrderedDict}
    class Reader(pickle.Unpickler):
        def find_class(self,module,name):
            if (module,name) not in allowed:
                raise ValueError(f'unexpected checkpoint type {module}.{name}')
            return allowed[module,name]
    total=starts=0
    for f in sorted((out/'checkpoints').glob('*.pkl')):
        objects=Reader(io.BytesIO(f.read_bytes())).load()
        first={}; last={}
        with gzip.open(out/'ledgers'/(f.stem+'.jsonl.gz'),'rt',encoding='utf8') as stream:
            for line in stream:
                row=json.loads(line)
                key='source' if row['scenario']=='source' else row['domain']+'/'+row['scenario']
                first.setdefault(key,row)
                last[key]=row
        match(set(last),set(objects),'checkpoint coverage')
        world=World(last['source']['seed'])
        for key,obj in objects.items():
            model=Reader(io.BytesIO(obj)).load()
            r=last[key]
            match(model.belief(r['badge']),r['p_after'],(f.name,key,'restored belief'))
            match(model.tick,160 if key=='source' else 280,(f.name,key,'restored clock'))
            total+=1
            if key!='source':
                source=Reader(io.BytesIO(objects['source'])).load()
                if r['method']=='baby_reset':
                    source.reset_meta()
                ep=world.round(r['domain'],r['scenario'],0)
                replay=job(source,ep)
                match(replay['probe'],first[key]['probe'],(f.name,key,'restore paid choice'))
                match(ep.task.options[replay['index']].badge,first[key]['badge'],(f.name,key,'restore route'))
                starts+=1
    save(out/'checkpoint_check.json',dict(status='passed',restored_states=total,restored_branch_starts=starts))


def match(actual,want,where):
    if isinstance(actual,float) and isinstance(want,(float,int)) and isclose(actual,want,abs_tol=1e-10):
        return
    if actual!=want:
        raise ValueError(f'{where}: actual={actual!r}, expected={want!r}')


def effect(world, before, domain, case, rows, i, kind):
    other=deepcopy(before)
    current=job(other,world.round(domain,case,i),omit=kind)
    start=i if kind=='investigation' else i+1
    actual=alternative=actual_expected=alternative_expected=0.
    actual_wins=alternative_wins=choices_differ=0
    for j in range(start,start+8):
        r=rows[j]
        ep=world.round(domain,case,j)
        alt=current if j==i else job(other,ep)
        badge=ep.task.options[alt['index']].badge
        actual+=r['net']; alternative+=alt['net']
        actual_wins+=r['success']; alternative_wins+=alt['success']
        actual_expected+=r['q'][r['badge']]*r['reward']-r['route_fee']-r['probe_fee']
        alternative_expected+=ep.probabilities[badge]*ep.task.reward-alt['route_fee']-alt['probe_fee']
        choices_differ+=badge!=r['badge'] or alt['probe']!=r['probe']
    return dict(seed=rows[i]['seed'],method='baby',domain=domain,scenario=case,episode=i,kind=kind,horizon=8,
        actual_net=actual,alternative_net=alternative,difference=actual-alternative,
        actual_successes=actual_wins,alternative_successes=alternative_wins,changed_choices=choices_differ,
        expected_difference=actual_expected-alternative_expected)


def check(out):
    start=time.perf_counter()
    manifest=read(out/'manifest.json')
    P=manifest['protocol']; seeds=manifest['seeds']
    match(read(out/'status.json')['state'],'complete','study completion')
    for key,value in manifest['source_sha256'].items():
        match(sha(ROOT.parent/key),value,key)
    stage1=ROOT.parent/'results/official'
    old=read(stage1/'manifest.json')
    for key,value in old['files'].items():
        match(sha(ROOT.parent/key),value,'Stage I '+key)
    match(sha(stage1/'summary.json'),read(stage1/'evidence_audit.json')['summary_sha256'],'Stage I summary')
    imports={x.module for x in ast.walk(ast.parse((ROOT/'policy.py').read_text(encoding='utf8'))) if isinstance(x,ast.ImportFrom)}
    match(imports,{'collections','dataclasses','random'},'isolated scheduler dependency surface')
    costs=defaultdict(list); early=defaultdict(list); sums=defaultdict(Counter)
    opportunities={}; source_for_ablation={}; traces={}; ckpts={}; samples=[]; total=Counter()
    retention_bounds=defaultdict(int)
    class ArchiveReader(pickle.Unpickler):
        def find_class(self,module,name):
            raise ValueError('outer checkpoint must contain only string keys and bytes')
    for seed in seeds:
        world=World(seed)
        for method in P['methods']:
            agent=Policy('baby' if method=='baby_reset' else method,P['policy_seed'])
            name=f'{seed}-{method}'
            trace=out/'traces'/(name+'.jsonl.gz')
            traces[trace.name]=sha(trace)
            checkpoint=out/'checkpoints'/(name+'.pkl')
            ckpts[checkpoint.name]=sha(checkpoint)
            meter=read(out/'resources'/(name+'.json')); match(checkpoint.stat().st_size,meter['checkpoint_bytes'],name)
            buffers=ArchiveReader(io.BytesIO(checkpoint.read_bytes())).load()
            if not all(type(k) is str and type(v) is bytes for k,v in buffers.items()) or len(buffers)!=13:
                raise ValueError('missing or invalid branch checkpoint')
            # Account separately for the runner parking source and branch copies, the
            # replay clone, complete checkpoint bytes, and the final serialization.
            bound=4*meter['peak_learned_bytes']+resident_bytes(buffers)+meter['checkpoint_bytes']+meter['replay_peak_bytes']
            retention_bounds[method]=max(retention_bounds[method],bound)
            if bound>P['cap_learned_bytes']:
                raise MemoryError('conservative retained learner and checkpoint estimate exceeds ceiling')
            if meter['peak_learned_bytes']>P['cap_learned_bytes'] or meter['process_peak_bytes']>P['cap_process_bytes']:
                raise MemoryError(name)
            groups=defaultdict(list)
            with gzip.open(out/'ledgers'/(name+'.jsonl.gz'),'rt',encoding='utf8') as ledger:
                for line in ledger:
                    r=json.loads(line)
                    groups[r['domain'],r['scenario']].append(r)
            digest=hashlib.sha256(); menus=hashlib.sha256()
            with gzip.open(trace,'rt',encoding='utf8') as tape:
                for domain,case in [('parcel','source'),*((d,c) for d in P['domains'] for c in P['conditions'])]:
                    rows=groups.pop((domain,case)); n=P['source_jobs'] if case=='source' else P['jobs']
                    match(len(rows),n,name)
                    policy=agent if case=='source' else deepcopy(agent)
                    if method=='baby_reset' and case!='source':
                        policy.reset_meta()
                    seen=set()
                    for i,r in enumerate(rows):
                        tag=(seed,method,domain,case,i)
                        match((r['seed'],r['method'],r['domain'],r['scenario'],r['i']),tag,tag)
                        ep=world.round(domain,case,i)
                        # A control stream checksum includes both options' private potential
                        # outcomes. This checksum is never available to an acting policy.
                        menus.update(packed([domain,case,i,r['options'],ep.probabilities,ep._correct,ep._bench,
                                             ep.task.probe_fee,ep.task.reward]).encode())
                        available={o.badge:o.fee for o in ep.task.options}
                        match(r['q'],ep.probabilities,tag); match(r['reward'],ep.task.reward,tag)
                        probe=r['probe']; badge=r['badge']
                        fee=ep.task.probe_fee if probe else 0.; route=available[badge]
                        match(r['probe_pass'],ep._bench[probe] if probe else None,tag)
                        match(r['success'],ep._correct[badge],tag)
                        net=int(r['success'])*ep.task.reward-route-fee
                        match(r['net'],net,tag); match(r['route_fee'],route,tag); match(r['probe_fee'],fee,tag)
                        e,f=json.loads(next(tape)),json.loads(next(tape))
                        for event,kind in [(e,'investigation'),(f,'production')]:
                            match((event['seed'],event['method'],event['domain'],event['scenario'],event['episode']),tag,tag)
                            match(event['kind'],kind,tag)
                            match(event['observation'],{'options':r['options'],'probe_fee':ep.task.probe_fee,'reward':ep.task.reward},tag)
                        allow=case!='source' and method=='baby' and i<=n-8
                        before=deepcopy(policy) if allow and len(seen)<6 else None
                        got=job(policy,ep)
                        match(e['reason'],got['why'],tag); match(f['reason'],got['decision'],tag)
                        match(got['probe'],probe,tag); match(ep.task.options[got['index']].badge,badge,tag)
                        match(got['success'],r['success'],tag); match(got['net'],net,tag)
                        match(f['outcome']['net'],net,tag); match(f['outcome']['production_ticks'],4,tag)
                        match(e['outcome']['fee'],fee,tag); match(e['change'],got['changes'],tag)
                        match(f['change'],got['revisions'],tag); match(f['outcome']['actions'],got['details']['actions'],tag)
                        if before:
                            for kind,eligible in [('investigation',probe is not None),
                                       ('production',i+8<n and abs(got['post']-got['pre'])>=.12)]:
                                key=(i//40,kind)
                                if eligible and key not in seen:
                                    seen.add(key); samples.append(effect(world,before,domain,case,rows,i,kind))
                        digest.update(packed([domain,case,i,probe,r['probe_pass'],badge,r['success'],r['net']]).encode())
                        stats=sums[method,domain,case]
                        stats.update(jobs=1,success=r['success'],probes=bool(probe),net=net,fees=fee)
                        if case!='source':
                            resource_score=ep.probabilities[badge]-(fee+route)/ep.task.reward
                            costs[seed,method,domain].append(resource_score)
                            if i<32 and domain=='stream':
                                early[seed,method].append(resource_score)
                        total.update(jobs=1,production_ticks=4,diagnostics=bool(probe),records=2)
                    if case=='source':
                        if method=='baby':
                            source_for_ablation[seed]=digest.hexdigest()
                        if method=='baby_reset':
                            match(digest.hexdigest(),source_for_ablation[seed],name+' exact source')
                        match(meter['source_digest'],digest.hexdigest(),name+' source')
                match(next(tape,None),None,name+' trailing events')
            match(groups,{},name+' extra case')
            match(digest.hexdigest(),meter['behavior_digest'],name+' replay')
            if seed in opportunities:
                match(menus.hexdigest(),opportunities[seed],name+' budget and paired environment')
            opportunities[seed]=menus.hexdigest()
        print(f'Audited {len(opportunities)}/{len(seeds)} paired worlds',flush=True)
    summary=read(out/'summary.json')
    for row in summary['groups']:
        st=sums.pop((row['method'],row['domain'],row['stage']))
        for col,k in [('episodes','jobs'),('successes','success'),('probes','probes'),('net_total','net'),('probe_fee_total','fees')]:
            match(row[col],st[k],col)
    match(sums,{},'missing summary rows')
    def interval(rows):
        rng=random.Random(P['bootstrap_seed']); size=len(rows)
        # Work in paired contrasts for each rival. Minimum contrast selects
        # the strongest competitor separately within each resampled cohort.
        diffs=[[r[0]-v for v in r[1:]] for r in rows]
        def est(ix):
            return min(sum(diffs[i][j] for i in ix)/size for j in range(len(diffs[0])))
        draws=sorted(est(rng.choices(range(size),k=size)) for _ in range(P['bootstrap_draws']))
        return est(range(size)),draws[int(.025*len(draws))],draws[int(.975*len(draws))]
    for c in summary['comparisons']:
        methods=['baby']+(['adaptive_slow','adaptive','adaptive_fast'] if c['control']=='best adaptive' else [c['control']])
        calculated=interval([[sum(costs[s,m,c['domain']])/len(costs[s,m,c['domain']]) for m in methods] for s in seeds])
        for a,b in zip(calculated,[c['effect'],*c['interval95']]):
            match(a,b,c['domain']+'/'+c['control'])
    tr=summary['transfer']
    for a,b in zip(interval([[mean(early[s,m]) for m in ('baby','baby_reset')] for s in seeds]),[tr['effect'],*tr['interval95']]):
        match(a,b,'volatility transfer')
    save(out/'effects.json',dict(selection=P['effects'],samples=samples))
    check_archives(out)
    save(out/'audit.json',dict(status='passed',source_commit=manifest['commit'],stage1_verified=True,
        matched_menus_sha256=opportunities,trace_hashes=traces,checkpoint_sha256=ckpts,
        independently_reconciled=dict(total),complete_choice_replay=True,intervals_verified=True,
        retained_with_runner_copies_bound=dict(retention_bounds),
        matched_economics_samples=len(samples),wall_s=time.perf_counter()-start))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    check(p.parse_args().out.resolve())
