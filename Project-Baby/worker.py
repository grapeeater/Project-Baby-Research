"""One seed, method and stage per OS process. Launched sequentially by study.py."""
import argparse
import gzip
import hashlib
import json
import pickle
import sys
import time
import tracemalloc
from collections import Counter
from pathlib import Path

import psutil
from accounting import resident_bytes
from brain import Planner
from common import State
import engine
import reference
import worlds

ROOT = Path(__file__).resolve().parent
P = json.loads((ROOT / 'protocol.json').read_text(encoding='utf-8'))


def dump_line(stream, value):
    stream.write(json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n')


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf-8')


def perform(out, seed, method, part):
    start = time.perf_counter()
    start_cpu = time.process_time()
    proc = psutil.Process()
    root = f'{seed}-{method}'
    tag = f'{root}-{part}'
    for name in ('episodes', 'traces', 'checkpoints', 'resources'):
        (out/name).mkdir(exist_ok=True, parents=True)
    # Trusted in-run checkpoint only. No checkpoint is accepted from viewer input.
    if part == 'source':
        agent = engine.make_agent(method)
    else:
        with (out/'checkpoints'/f'{root}-source.pkl').open('rb') as f:
            agent = pickle.load(f)
    rules = worlds.Rules(seed)
    R = dict.fromkeys(('rss_peak','workspace_peak','peak_learned_bytes','fit_ns','learning_ns',
                       'exploration_ns','discovery_actions','discovery_probe_fee','discovery_failures',
                       'discovery_abstentions','discovery_resets','memory_audit_ns','checkpoint_bytes',
                       'discovery_successes','eval_decision_ns','stream_peak_retained_bytes'), 0)
    R.update(method=method, seed=seed, part=part, workspace_samples=[], lessons=[])
    digest = hashlib.sha256()
    last_bytes = 0

    def audit():
        nonlocal last_bytes
        t = time.perf_counter_ns()
        last_bytes = resident_bytes(agent)
        R['memory_audit_ns'] += time.perf_counter_ns()-t
        R['peak_learned_bytes'] = max(R['peak_learned_bytes'], last_bytes)
        info = proc.memory_info()
        R['rss_peak'] = max(R['rss_peak'], info.rss, getattr(info,'peak_wset',0))
        if last_bytes > P['learning_bytes'] or R['rss_peak'] > P['rss_bytes']:
            raise MemoryError('resource ceiling reached: '+str((last_bytes, R['rss_peak'])))
        if time.perf_counter()-start > P['worker_seconds']:
            raise TimeoutError('stage deadline')
        return last_bytes

    with (out/'episodes'/f'{tag}.jsonl').open('w',encoding='utf-8') as scored, gzip.open(
            out/'traces'/f'{tag}.jsonl.gz','wt',encoding='utf-8',compresslevel=2) as trace:
        def assess(stage, split, domain, book, cycles, clear=True):
            if clear:
                agent.cache.clear()
            cases = worlds.boards(split, seed, book)
            fees = {}
            audit()
            for ix, (cycle, label, board, goal, bit) in enumerate(engine.episodes(cases,book,seed,stage,cycles)):
                if (label,goal) not in fees:
                    ok, cost, _ = reference.solve(book, board, goal, State(remaining=board.horizon))
                    fees[label,goal] = (ok, cost if ok else None)
                possible, best_fee = fees[label,goal]
                ns, costs, counts = [], 0, Counter()
                claimed = False
                for state, action, reason, after, emit, done, success, latency in engine.evaluate(
                        agent,book,board,goal,bit,decision_ms=P['decision_ms']):
                    if not ns:
                        claimed = reason['feasible']
                    ns.append(latency)
                    for name in ('expansions','hits','cross_caller_hits','dependency_checks','evictions','invalidations'):
                        counts[name] += reason[name]
                    costs += board.nodes[state.node].price if action=='read' else 0
                    R['stream_peak_retained_bytes'] = max(R['stream_peak_retained_bytes'],
                                                          worlds.stream_workspace(board, after))
                    measured = audit() if done and ix % 12 == 0 else None
                    record = engine.event(stage,domain,label,method,ix,goal,board,state,action,emit,
                                          after,done,success,reason,[],measured)
                    record['decision_ns'] = latency
                    dump_line(trace,record)
                R['eval_decision_ns'] += sum(ns)
                dump_line(scored, dict(seed=seed,method=method,stage=stage,domain=domain,scenario=label,
                          episode=ix,variant=bit,cycle=cycle,goal=goal,success=success,oracle_feasible=possible,
                          oracle_fee=best_fee,claimed=claimed,probe_fee=costs,actions=len(ns),decision_ns=ns,
                          peak_learned_bytes=last_bytes,**counts))
            audit()
            # Distinct replay, outside timed samples. Capture traced allocator high-water
            # rise including in-flight cache build. The retained part is reported separately.
            scratch = Planner(agent.mode,agent.model,max_entries=agent.max_entries)
            t = time.perf_counter_ns()
            tracemalloc.start()
            base = tracemalloc.get_traced_memory()[0]
            high = base
            largest_transient = 0
            for _, board in cases:
                for g in book.goals:
                    before = tracemalloc.get_traced_memory()[0]
                    tracemalloc.reset_peak()
                    scratch.decide(board,g,State(remaining=board.horizon))
                    after, top = tracemalloc.get_traced_memory()
                    largest_transient = max(largest_transient, top-max(before,after))
                    high = max(high,top)
            current = tracemalloc.get_traced_memory()[0]
            tracemalloc.stop()
            R['workspace_samples'].append(dict(stage=stage,peak_increment=high-base,
                  still_allocated=current-base, released_by_end=high-current,
                  decision_transient_bytes=largest_transient,
                  replay_ns=time.perf_counter_ns()-t))
            R['workspace_peak'] = max(R['workspace_peak'],high-base)
            if resident_bytes(scratch)>P['learning_bytes']:
                raise MemoryError('instrumented replay exceeded learned ceiling')

        def acquire(phase, book, n, milestones):
            driver = iter(engine.exploration(seed,phase,n,book))
            audit()
            while True:
                t = time.perf_counter_ns()
                try:
                    record = next(driver)
                except StopIteration:
                    break
                R['exploration_ns'] += time.perf_counter_ns()-t
                ix,label,board,goal,state,action,emit,after,done,score = record
                t = time.perf_counter_ns()
                changes = agent.model.observe(board,goal,state,action,emit,score)
                R['learning_ns'] += time.perf_counter_ns()-t
                engine.update_digest(digest,record)
                R['discovery_actions'] += 1
                if action=='read':
                    R['discovery_probe_fee'] += board.nodes[state.node].price
                if done:
                    R['discovery_resets'] += 1
                    R['discovery_failures'] += int(score is False)
                    R['discovery_successes'] += int(score is True)
                    R['discovery_abstentions'] += int(score is None)
                if done and ix+1 in milestones and method=='gru':
                    t = time.perf_counter_ns()
                    changes += agent.model.fit(P['neural_steps_per_lesson'])
                    R['fit_ns'] += time.perf_counter_ns()-t
                measured = audit() if changes or done and ix % 16==0 else None
                dump_line(trace,engine.event(phase,'source' if phase=='discover' else 'drift',label,
                       method,ix,goal,board,state,action,emit,after,done,score,
                       {'policy':'shared randomized explorer'},changes,measured))
                if done and ix+1 in milestones:
                    R['lessons'].append(dict(episode=ix+1,actions=R['discovery_actions'],
                        bytes=audit(),readers={b:agent.model.sensor(b) for b in book.badges},
                        outputs={g:agent.model.output_masks(g) for g in book.goals}))
                    if phase=='discover':
                        assess(f'lesson{ix+1}','train','source',book,1)
        # Nonbinding cardinal cap exceeds the tiny test domains' full cache. Ordinary
        # caching can keep every entry if it fits the same measured byte ceiling.
        agent.max_entries = 4096
        if part=='source':
            assess('cold','train','source',rules,1)
            acquire('discover',rules,P['classroom_episodes'],P['lessons'])
            assess('parcel','parcel','parcel',rules,P['cycles'])
        else:
            assess('parser','parser','parser',rules,P['cycles'])
            changed = rules.shifted()
            assess('drift_before','drift','drift',changed,1)
            acquire('adapt',changed,P['drift_episodes'],[P['drift_episodes']])
            assess('drift_after','drift','drift',changed,1,clear=False)
    checkpoint = out/'checkpoints'/f'{tag}.pkl'
    audit()
    with checkpoint.open('wb') as target:
        pickle.dump(agent,target,protocol=5)
    R['checkpoint_bytes'] = checkpoint.stat().st_size
    audit()
    R.update(discovery_digest=digest.hexdigest(),elapsed_s=time.perf_counter()-start,
             cpu_s=time.process_time()-start_cpu)
    write_json(out/'resources'/f'{tag}.json',R)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('seed',type=int)
    parser.add_argument('method',choices=P['methods'])
    parser.add_argument('part',choices=('source','transfer'))
    args=parser.parse_args()
    perform(args.out,args.seed,args.method,args.part)
