"""Registered statistics; reading private scoring labels happens only after decisions."""
from collections import Counter, defaultdict
import gzip
import json
import random
from statistics import fmean


def records(file):
    with gzip.open(file,'rt',encoding='utf8') as stream:
        for line in stream:
            yield json.loads(line)


def best_index(row, law):
    opts=row['options']
    return max(range(len(opts)),key=lambda i:row['reward']*law[opts[i]['badge']]-opts[i]['fee'])


def recover(rows):
    cases=[]
    points=rows[0]['changes']
    for start,end in zip(points, [*points[1:],len(rows)]):
        old=rows[start-1]['q']
        target=rows[start]['target']
        previous=old[target]
        plateau=rows[end-1]['q'][target]
        direction=1 if plateau>previous else -1
        midpoint=(previous+plateau)/2
        detection=None
        recent=[]
        delay=None
        for r in rows[start:end]:
            if detection is None and abs(plateau-previous)>=.15 and direction*(r['pred'][target]-midpoint)>=0:
                detection=r['i']-start+1
            opts=r['options']
            ix=best_index(r,r['q'])
            other=1-ix
            margin=r['reward']*(r['q'][opts[ix]['badge']]-r['q'][opts[other]['badge']])-opts[ix]['fee']+opts[other]['fee']
            if margin<.25 or ix==best_index(r,old):
                continue
            recent.append(opts[ix]['badge']==r['badge'])
            if delay is None and len(recent)>=5 and sum(recent[-5:])>=4:
                delay=r['i']-start+1
        cases.append(dict(seed=rows[0]['seed'],domain=rows[0]['domain'],scenario=rows[0]['scenario'],
                 method=rows[0]['method'],onset=start,length=end-start,eligible=len(recent),recovered=delay,
                 restricted_delay=delay if delay is not None else end-start,detection_proxy=detection))
    return cases


def calc(rows):
    a=Counter()
    lat=[]
    for r in rows:
        reward=r['reward']
        opts=r['options']; ix=best_index(r,r['q']); best=opts[ix]
        forecast=opts[best_index(r,r['pred'])]['badge']
        chosen=r['badge']; paid=r['probe'] is not None
        u=r['q'][chosen]-(r['probe_fee']+r['route_fee'])/reward
        oracle=r['q'][best['badge']]-best['fee']/reward
        a.update(dict(n=1,wins=int(r['success']),probes=int(paid),fees=r['probe_fee'],
               route_fees=r['route_fee'],net=r['net'],expected=u,realized=r['net']/reward,regret=oracle-u,
               changes_of_choice=int(paid and forecast!=chosen),optimal=int(chosen==best['badge']),
               sentinel_n=int(r['sentinel']),sentinel_right=int(r['sentinel'] and chosen==best['badge']),
               calibration=fmean(abs(r['q'][b]-p) for b,p in r['pred'].items()),
               retention=abs(r['q'][r['other']]-r['pred'][r['other']]),
               redundant=int(paid and max(o['fee'] for o in opts)<.99*reward and forecast==chosen==best['badge']),
               decisions_ns=r['route_ns']+r['begin_ns'],updates_ns=r['update_ns']))
        lat.append((r['begin_ns']+r['route_ns'])/1e6)
    n=a['n']; lat.sort()
    return dict(episodes=n,success_rate=a['wins']/n,expected_net_fraction=a['expected']/n,net_mean=a['net']/n,
         net_total=a['net'],realized_net_fraction=a['realized']/n,mean_regret=a['regret']/n,
         probe_rate=a['probes']/n,probes=int(a['probes']),probe_fee_total=a['fees'],
         route_fee_total=a['route_fees'],successes=int(a['wins']),investigation_switches=int(a['changes_of_choice']),
         optimal_rate=a['optimal']/n,calibration_error=a['calibration']/n,retention_error=a['retention']/n,
         sentinel_jobs=int(a['sentinel_n']),sentinel_correct=int(a['sentinel_right']),
         ordinary_same_choice_tests=int(a['redundant']),decision_p50_ms=lat[len(lat)//2],
         decision_p95_ms=lat[min(len(lat)-1,int(.95*len(lat)))],peak_learned_bytes=max(r['bytes'] for r in rows),
         decisions_ns=int(a['decisions_ns']),updates_ns=int(a['updates_ns']))


def comparison(arrays, draws, seed):
    # Rows correspond to paired worlds; columns are Baby then candidate controls.
    ids=list(range(len(arrays)))
    def statistic(sample):
        means=[fmean(arrays[i][c] for i in sample) for c in range(len(arrays[0]))]
        return means[0]-max(means[1:])
    rng=random.Random(seed)
    estimates=sorted(statistic(rng.choices(ids,k=len(ids))) for _ in range(draws))
    return dict(effect=statistic(ids),interval95=[estimates[int(.025*draws)],estimates[int(.975*draws)]])


def summarize(out):
    manifest=json.loads((out/'manifest.json').read_text())
    P=manifest['protocol']; seeds=manifest['seeds']; methods=P['methods']
    buckets=defaultdict(list); byworld={}; recoveries=[]; sources=[]; resources=[]
    for file in sorted((out/'ledgers').glob('*.jsonl.gz')):
        bycase=defaultdict(list)
        for row in records(file):
            bycase[row['domain'],row['scenario']].append(row)
        for (d,c), rows in bycase.items():
            stats=calc(rows)
            m=rows[0]['method']; s=rows[0]['seed']
            byworld[s,m,d,c]=stats|dict(first32=calc(rows[:32])['expected_net_fraction'],
                early=calc(rows[:30])['calibration_error'],late=calc(rows[-30:])['calibration_error'])
            buckets[m,d,c].extend((r['begin_ns']+r['route_ns'])/1e6 for r in rows)
            if c!='source':
                recoveries.extend(recover(rows))
        resources.append(json.loads((out/'resources'/(file.name.split('.')[0]+'.json')).read_text()))
    def world_mean(seed,method,domain,key):
        return fmean(byworld[seed,method,domain,c][key] for c in P['conditions'])
    compare=[]; tests={}
    adaptive=['adaptive_slow','adaptive','adaptive_fast']
    for d in P['domains']:
        for label,rivals in [('best adaptive',adaptive),('scheduled',['scheduled']),('periodic',['periodic'])]:
            arrays=[[world_mean(s,m,d,'expected_net_fraction') for m in ['baby',*rivals]] for s in seeds]
            diff=comparison(arrays,P['bootstrap_draws'],P['bootstrap_seed'])
            compare.append(dict(domain=d,control=label,**diff))
            tests[f'{d} net vs {label}']=diff['interval95'][0]>=(.01 if label=='best adaptive' else 0.)
        best=max(adaptive,key=lambda m:fmean(world_mean(s,m,d,'expected_net_fraction') for s in seeds))
        tests[f'{d} success noninferiority']=fmean(world_mean(s,'baby',d,'success_rate')-
                world_mean(s,best,d,'success_rate') for s in seeds)>=-.02
        rel=[x for x in recoveries if x['domain']==d and x['method']=='baby' and
             x['scenario'] in ('sudden','recurrence') and x['eligible']>=5]
        tests[f'{d} recovery']=bool(rel) and fmean(x['recovered'] is not None for x in rel)>=.70
        tests[f'{d} retention']=fmean(byworld[s,'baby',d,'stable']['retention_error'] for s in seeds)<=.20
        tests[f'{d} stable fees']=sum(byworld[s,'baby',d,'stable']['probe_fee_total']-
                                         byworld[s,'periodic',d,'stable']['probe_fee_total'] for s in seeds)<=0
    early=comparison([[world_mean(s,m,'stream','first32') for m in ('baby','baby_reset')] for s in seeds],
                     P['bootstrap_draws'],P['bootstrap_seed'])
    tests['learned investigation transfer']=early['interval95'][0]>0
    tests['autonomous choices all worlds']=all(0<sum(byworld[s,'baby',d,c]['probes'] for d in P['domains']
          for c in P['conditions'])<P['jobs']*len(P['domains'])*len(P['conditions']) and
          sum(byworld[s,'baby',d,c]['investigation_switches'] for d in P['domains'] for c in P['conditions'])>0
          for s in seeds)
    tests['budgets']=all(r['peak_learned_bytes']<=P['cap_learned_bytes'] and
                          r['process_peak_bytes']<=P['cap_process_bytes'] for r in resources)
    groups=[]
    totals={'episodes','net_total','probe_fee_total','route_fee_total','successes','probes','investigation_switches',
            'sentinel_jobs','sentinel_correct','ordinary_same_choice_tests','decisions_ns','updates_ns'}
    for (m,d,c), latency in sorted(buckets.items()):
        valid=[x for x in recoveries if (x['method'],x['domain'],x['scenario'])==(m,d,c) and x['eligible']>=5]
        per=[byworld[s,m,d,c] for s in seeds]
        merged={k:sum(r[k] for r in per) if k in totals else fmean(r[k] for r in per)
                for k in per[0] if k not in ('early','late','first32')}
        latency.sort()
        merged.update(decision_p50_ms=latency[len(latency)//2],decision_p95_ms=latency[int(.95*len(latency))],
                      peak_learned_bytes=max(r['peak_learned_bytes'] for r in per))
        groups.append(dict(method=m,domain=d,stage=c,**merged,
             early_mae=fmean(byworld[s,m,d,c]['early'] for s in seeds),
             late_mae=fmean(byworld[s,m,d,c]['late'] for s in seeds),
             recovery_delay=fmean(x['restricted_delay'] for x in valid) if valid else None,
             recovered=sum(x['recovered'] is not None for x in valid),evaluable=len(valid)))
    maxima={m:{key:max(r[key] for r in resources if r['method']==m)
         for key in ('peak_learned_bytes','process_peak_bytes','replay_peak_bytes','replay_released_bytes')} for m in methods}
    return dict(protocol=P['id'],groups=groups,comparisons=compare,transfer=early,resources=maxima,
                recoveries=recoveries,per_world=[dict(seed=s,method=m,domain=d,stage=c,**v)
                  for (s,m,d,c),v in sorted(byworld.items())],
                decision=dict(tests=tests,performance_gate=all(tests.values()),
                     recommendation='eligible pending independent verification' if all(tests.values()) else 'remain newborn'))
