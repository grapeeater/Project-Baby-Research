"""Independent replay of decisions, primitive physics, evidence and registered metrics."""
import argparse
import ast
from collections import Counter, defaultdict
from dataclasses import asdict
import gzip
import hashlib
import json
from math import isclose
from pathlib import Path
import pickle
import time

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def normalized(obj):
    return json.loads(json.dumps(obj,allow_nan=False))


def equal(a,b,tag):
    if a!=b:
        raise ValueError(f"{tag}: actual {str(a)[:175]}, expected {str(b)[:175]}")


def close(a,b,tag):
    if not isclose(a,b,abs_tol=1e-10,rel_tol=1e-10):
        raise ValueError(f"{tag}: actual {a}, expected {b}")


def reference_goal(task,state):
    return all(state[i]==3 for i in task.goals)


def reference_step(task,state,action,buttons):
    """Mechanism table is scorer-private. Only the before and after states reach the learner."""
    node,choice=action
    if type(node) is not int or type(choice) is not int or not 0<=node<len(state) or not 0<=choice<4:
        raise ValueError("Out-of-space primitive")
    level=state[node]
    if level==3 or choice!=buttons[node][level]:
        return state
    if level==2 and any(state[parent]<3 for parent,child in task.links if child==node):
        return state
    return state[:node]+(level+1,)+state[node+1:]


def required_stations(task,state):
    seen=set()
    frontier=list(task.goals)
    while frontier:
        node=frontier.pop()
        if state[node]!=3 and node not in seen:
            seen.add(node)
            frontier.extend(p for p,c in task.links if c==node)
    return seen


def optimum(task,state):
    # Each productive primitive advances one dial once; a topological traversal
    # of the observed DAG attains this lower bound when given the hidden buttons.
    return sum(3-state[node] for node in required_stations(task,state))


def work_score(success,actions,budget):
    return float(success)-actions/(2*budget)


def feed_hash(stream,obj):
    stream.update(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode())
    stream.update(b"\n")


def detach(serialized):
    from .public import Task
    equal(set(serialized),{"attrs","links","goals"},"public observation keys")
    return Task(attrs=tuple(tuple(x) for x in serialized["attrs"]),
                links=tuple(tuple(x) for x in serialized["links"]),goals=tuple(serialized["goals"]))


def check_inputs():
    """The controller must be independent of simulator, experiment and audit modules."""
    tree=ast.parse((HERE/"learner.py").read_text(encoding="utf8"))
    modules=set()
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            modules.update(n.name for n in node.names)
        elif isinstance(node,ast.ImportFrom):
            modules.add(node.module or "")
        elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in {"eval","exec","open","__import__"}:
            raise ValueError("Out-of-contract learner input: "+node.func.id)
    forbidden={"world","study","analysis","verify","os","sys","pathlib","gc","inspect","pickle","subprocess"}
    if any(name.split(".")[-1] in forbidden for name in modules):
        raise ValueError(f"Unexpected controller dependency {modules & forbidden}")
    return sorted(modules)


def read_checkpoint(path):
    """Accept study-owned Python data and the declared controller types only."""
    from . import learner,public
    import builtins
    import collections
    class Reader(pickle.Unpickler):
        def find_class(self,module,name):
            if module==learner.__name__ and isinstance(getattr(learner,name,None),type):
                return getattr(learner,name)
            if module==public.__name__ and name=="Task":
                return public.Task
            if module=="collections" and name in {"Counter","defaultdict","deque","OrderedDict"}:
                return getattr(collections,name)
            if module=="builtins" and name in {"set","list","tuple","dict","int","float","bool"}:
                return getattr(builtins,name)
            raise ValueError(f"Unregistered checkpoint type {module}.{name}")
    with path.open("rb") as f:
        return Reader(f).load()



def check_skill(reason, action, previous, evidence):
    if reason.get("mode") != "procedure":
        return None
    script=reason["script"]
    origin=reason["origin"]
    if len(script)!=3 or len(origin)!=3 or len(set(origin))!=3:
        raise ValueError("Ungrounded learned procedure")
    source=None
    for level,(button,ordinal) in enumerate(zip(script,origin)):
        if ordinal not in evidence:
            raise ValueError("Procedure cited an unseen outcome")
        phase,episode,station,start,end,observed=evidence[ordinal]
        if (start,end,observed)!=(level,level+1,button):
            raise ValueError("Procedure cites an unsuccessful primitive or wrong level")
        if source is None:
            source=(phase,episode,station)
        equal(source,(phase,episode,station),"procedure assembled from one completed past station")
    current,pressed=action
    equal(script[previous[current]],pressed,"procedure dispatched public primitive")
    return (tuple(script),source)


def composition_counts(used,needed):
    """Distinguish repeated use from two different source procedures actually completed."""
    grounded={}
    for node,levels in used.items():
        if node not in needed or set(levels)!={0,1,2}:
            continue
        scripts=[levels[i] for i in range(3)]
        if len({s[0] for s in scripts})==1 and all(s[1][0]=="source" for s in scripts):
            grounded[node]=scripts[0]
    values=list(grounded.values())
    independently_composed=any(
        a[0]!=b[0] and a[1][:2]!=b[1][:2]
        for i,a in enumerate(values) for b in values[i+1:])
    return dict(grounded_stations=len(grounded),
                reused_source_procedure_twice=int(len(grounded)>=2),
                two_distinct_independently_acquired=int(independently_composed))


def replay_episode(controller, episode, row, evidence, authority):
    task=detach(row["task"])
    equal(normalized(asdict(episode.task)),row["task"],"simulator public menu")
    state=tuple(row["initial"])
    equal(tuple(episode.state),state,"initial dials")
    required=required_stations(task,state)
    distance=optimum(task,state)
    equal(distance,row["optimal"],"minimum productive primitives")
    controller.start(task)
    used=defaultdict(dict)
    probes=0
    for index,step in enumerate(row["steps"]):
        if index>=row["budget"] or reference_goal(task,state):
            raise ValueError("Episode continued past its stopping condition")
        action=controller.choose(task,state,row["budget"]-index)
        equal(list(action) if action is not None else None,step["action"],"public-only decision")
        equal(normalized(controller.last),step["decision"],"decision evidence")
        equal(list(state),step["before"],"before observation")
        source=check_skill(step["decision"],action,state,evidence)
        after=reference_step(task,state,action,episode.buttons)
        equal(list(after),step["after"],"independent primitive physics")
        if source is not None and state!=after:
            used[action[0]][state[action[0]]]=source
        if state==after:
            probes+=1
        controller.observe(task,state,action,after,learn=row["learn"])
        equal(normalized(controller.last_update),step["update"],"public-only learner update")
        if row["learn"]:
            ordinal=authority+index+1
            equal(controller.last_update["step"],ordinal,"observation ordinal")
            evidence[ordinal]=(row["phase"],row["episode"],action[0],
                               state[action[0]],after[action[0]],action[1])
        state=after
    success=reference_goal(task,state)
    consumed=len(row["steps"])
    if not success and consumed<row["budget"]:
        equal(controller.choose(task,state,row["budget"]-consumed),None,"early stop")
    equal(success,row["success"],"objective")
    equal(consumed,row["used"],"charged actions")
    equal(success and consumed==distance,row["flawless"],"without a wasted action")
    close(work_score(success,consumed,row["budget"]),row["score"],"registered return")
    for field in ("decision_ns","update_ns"):
        if row[field]<0:
            raise ValueError(f"Negative measured {field}")
    return dict(**composition_counts(used,required),unsuccessful_primitives=probes,
                routed_procedure_primitives=sum(s["decision"].get("mode")=="procedure" for s in row["steps"]))



def canonical(value):
    if isinstance(value,dict):
        return tuple(sorted(((repr(k),canonical(v)) for k,v in value.items())))
    if isinstance(value,(tuple,list)):
        return tuple(canonical(v) for v in value)
    if isinstance(value,set):
        return tuple(sorted(canonical(v) for v in value))
    if hasattr(value,"__dict__"):
        return (type(value).__qualname__,canonical(vars(value)))
    return value


def fingerprint(agent):
    return hashlib.sha256(pickle.dumps(agent.learned_state(),protocol=5)).hexdigest()


def chain_outcomes(row):
    productive=defaultdict(list)
    for t in row["steps"]:
        node,button=t["action"]
        level=t["before"][node]
        if t["after"][node]==level+1:
            productive[node].append((level,button,t["decision"]))
    return {node:(tuple(button for _,button,_ in path),
                  all(d["mode"]=="procedure" for _,_,d in path) and
                  len({d["skill"] for _,_,d in path})==1)
            for node,path in productive.items() if [level for level,_,_ in path]==[0,1,2]}


def invariant_allocations(config):
    seen=set()
    for sub in (".","stage2","stage3"):
        manifest=read(HERE.parent/sub/"results"/"official"/"manifest.json")
        seen.update(manifest["seeds"])
        seen.add(manifest["protocol"]["development_seed"])
    here=[*config["official"],*config["dev"]]
    equal(len(here),len(set(here)),"distinct Stage IV calibration and formal seeds")
    equal(seen.intersection(here),set(),"fresh Stage IV seeds")


def worker(out,p,seed,method,totals):
    from .learner import Controller
    from .world import World

    world=World(seed)
    worker_name=f"{seed}-{method}"
    trace=out/"traces"/(worker_name+".jsonl.gz")
    directory=out/"checkpoints"/worker_name
    meter=read(out/"resources"/(worker_name+".json"))
    equal([meter["seed"],meter["method"]],[seed,method],"resource identity")
    equal(set(x.name for x in directory.glob("*.pkl")),{phase[0]+".pkl" for phase in p["phases"]},
          "checkpoint branch inventory")
    checks=Counter()
    opp=hashlib.sha256()
    checkpoints={}
    sources={}
    solo=defaultdict(set)
    phases={}
    first=None
    for label in ("peak_learned_bytes","process_peak_bytes"):
        cap=p["knobs"]["memory_bytes" if label=="peak_learned_bytes" else "process_bytes"]
        if not 0<meter[label]<=cap:
            raise ValueError("Resource limit or invalid measurement "+label)
    if not 0<meter["wall_s"]<=p["knobs"]["worker_s"]:
        raise ValueError("Worker deadline")
    with gzip.open(trace,"rt",encoding="utf8") as stream:
        for phase,gen,n,budget,parent,learn in p["phases"]:
            agent=Controller(method) if parent is None else read_checkpoint(directory/(parent+".pkl"))
            evidence={} if parent is None else sources[parent].copy()
            branch=meter["branches"][phase]
            initial=agent.learned_state()
            equal(fingerprint(agent),branch["initial_hash"],"fork source fingerprint")
            for i in range(n):
                row=json.loads(next(stream))
                equal([row[k] for k in ("seed","method","phase","gen","episode","budget","learn")],
                      [seed,method,phase,gen,i,budget,learn],"record identity/allocated budget")
                ep=world.episode(gen,i)
                feed_hash(opp,[phase,i,row["task"],ep.state,ep.buttons,budget])
                if gen=="transfer":
                    if {ep.task.attrs[node] for node in ep.task.goals}&set(world.source_pairs):
                        raise ValueError("Memorized conjunction in the transfer panel")
                actions=len(evidence)
                check=replay_episode(agent,ep,row,evidence,actions)
                if not learn:
                    equal(agent.learned_state(),initial,"frozen persistent state")
                if not 0<=row["peak_ns"]<=p["knobs"]["decision_ms"]*1e6:
                    raise ValueError("Primitive/update latency limit")
                completed=chain_outcomes(row)
                if phase=="source":
                    if first is None:
                        for pos,step in enumerate(row["steps"],1):
                            if step["update"]["discovered_skill"] is not None:
                                first=actions+pos
                                break
                    if row["success"] and len(ep.task.goals)==1 and not ep.task.links:
                        script,_=completed[ep.task.goals[0]]
                        solo[script].add(i)
                required=required_stations(ep.task,tuple(row["initial"]))
                used={s for node,(s,executed) in completed.items() if executed and node in required and s in solo}
                composed=(row["success"] and
                          any(s!=t and any(a!=b for a in solo[s] for b in solo[t]) for s in used for t in used))
                groups=[phase]+([phase+"_first8"] if i<8 else [])+([phase+"_last8"] if i>=n-8 else [])
                for name in groups:
                    c=totals[seed,method,name]
                    c.update(n=1,success=row["success"],flawless=row["flawless"],score=row["score"],
                        optimal=row["optimal"],used=row["used"],composed=composed,
                        procedure_actions=check["routed_procedure_primitives"],
                        expansions=sum(t["decision"]["expanded"] for t in row["steps"]),
                        unknown=sum(t["decision"]["mode"]=="explore" for t in row["steps"]),
                        decision_ns=row["decision_ns"],update_ns=row["update_ns"],
                        origin_composed=int(row["success"] and check["two_distinct_independently_acquired"]))
                checks.update(episodes=1,interactions=row["used"],public_choices=row["used"],
                              decision_ns=row["decision_ns"],update_ns=row["update_ns"])
            phases[phase]=n
            equal(fingerprint(agent),branch["final_hash"],"replayed persistent state")
            equal(normalized(agent.public_report()),branch["report"],"checkpoint support report")
            checkpoint=directory/(phase+".pkl")
            equal(checkpoint.stat().st_size,branch["checkpoint_bytes"],"checkpoint bytes")
            if checkpoint.stat().st_size+meter["peak_learned_bytes"]>p["knobs"]["memory_bytes"]:
                raise ValueError("Active state plus serialization exceeded limit")
            restored=read_checkpoint(checkpoint)
            equal(canonical(vars(agent)),canonical(vars(restored)),"restored full controller")
            checkpoints[phase]=digest(checkpoint)
            checks["restored_checkpoints"]+=1
            if learn:
                sources[phase]=evidence
        equal(next(stream,None),None,"trailing episodes")
    for k in ("interactions","decision_ns","update_ns"):
        equal(checks[k],meter[k],"meter "+k)
    return checks,opp.hexdigest(),checkpoints,first,len(solo)


def check_numbers(summary,totals,p,seeds,discoveries):
    """Rebuild the paired intervals by resampling world-level mean contrasts."""
    import numpy as np
    from random import Random
    def value(s,m,phase,metric):
        x=totals[s,m,phase]
        return x[metric]/x["n"]
    decimal=("success","flawless","score","used","optimal","composed")
    for row in summary["worlds"]:
        k=(row["seed"],row["method"],row["phase"])
        c=totals[k]
        if not c:
            raise ValueError("Unknown world summary")
        for field in decimal:
            close(row[field],value(*k,field),"per-world "+field)
        for field,actual in (("n","n"),("steps","used"),("successes","success"),("procedure_actions","procedure_actions"),
                             ("decision_ns","decision_ns"),("update_ns","update_ns"),("expansions","expansions"),
                             ("unknown","unknown")):
            equal(row[field],c[actual],"per-world "+field)
    equal(len(summary["worlds"]),len(p["phases"])*len(p["methods"])*len(seeds),"world summary coverage")
    for m in p["methods"]:
        for phase,row in summary["rates"][m].items():
            for field in decimal:
                close(row[field],sum(value(s,m,phase,field) for s in seeds)/len(seeds),"pooled "+field)
        ds=[discoveries[s,m] for s in seeds]
        first=[a for a,_ in ds if a is not None]
        rates=summary["rates"][m]["source"]
        equal(len(first),rates["worlds_with_skill"],"worlds discovering a procedure")
        close(sum(n for _,n in ds)/len(ds),rates["distinct_solo_scripts_mean"],"source script inventory")
        if first:
            close(sum(first)/len(first),rates["first_skill_mean"],"experience to first procedure")
        else:
            equal(rates["first_skill_mean"],None,"no learned procedure")
    rng=Random(p["knobs"]["bootstrap_seed"])
    n=len(seeds)
    ix=np.asarray([rng.choices(range(n),k=n) for _ in range(p["knobs"]["bootstrap"])])
    def verify_interval(contrasts,record):
        samples=np.asarray(contrasts)
        draws=samples[:,ix].mean(axis=-1).min(axis=0)
        close(record["effect"],samples.mean(axis=-1).min(),"paired point estimate")
        expected=np.quantile(draws,[.025,.975])
        for actual,ref in zip(record["interval"],expected,strict=True):
            close(actual,ref,"paired confidence limit")
    for phase,contrasts in summary["comparisons"].items():
        for rival,metrics in contrasts.items():
            rivals=p["controls"] if rival=="strongest" else [rival]
            for name,record in metrics.items():
                cols=[]
                for other in rivals:
                    if name=="action_saving":
                        col=[1-value(s,"baby",phase,"used")/value(s,other,phase,"used") for s in seeds]
                    else:
                        col=[value(s,"baby",phase,name)-value(s,other,phase,name) for s in seeds]
                    cols.append(col)
                verify_interval(cols,record)
    verify_interval([[value(s,"baby","retention_after","score")-value(s,"baby","retention_before","score")
                     for s in seeds]],summary["retention"])
    baby=summary["rates"]["baby"]
    primary=[summary["comparisons"][k]["strongest"] for k in ("transfer","composition")]
    gates=dict(heldout_mastery=all(baby[k]["success"]>=.90 and baby[k]["flawless"]>=.8
                                    for k in ("transfer","composition")),
        material_advantage=(all(r["score"]["interval"][0]>=.03 for r in primary) or
                            all(r["action_saving"]["interval"][0]>=.1 and r["success"]["interval"][0]>=-.02 for r in primary)),
        role_transfer=summary["comparisons"]["transfer"]["conjunction"]["score"]["interval"][0]>0.,
        independent_procedure_composition=baby["composition"]["composed"]>=.5,
        change_mastery=baby["change_last8"]["success"]>=.9 and baby["change_last8"]["flawless"]>=.8,
        retention=summary["retention"]["interval"][0]>=-.03)
    equal(gates,summary["gates"],"registered advancement gates")
    equal(all(gates.values()), summary["performance_pass"],"performance decision")
    return gates



def check(out):
    out=Path(out)
    clock,cpu=time.monotonic(),time.process_time()
    manifest=read(out/"manifest.json")
    config=read(HERE/"protocol.json")
    equal(config,manifest["protocol"],"registered design")
    invariant_allocations(config)
    seeds=manifest["seeds"]
    if manifest["development"]:
        if seeds not in (config["dev"],config["dev"][:1]):
            raise ValueError("Unknown development allocation")
    else:
        equal(seeds,config["official"],"official allocation")
    for name,hash_value in manifest["source_sha256"].items():
        equal(digest(HERE.parent/name),hash_value,"frozen source "+name)
    status=read(out/"status.json")
    equal(status["state"],"complete","study status")
    if not 0<status["wall_s"]<=config["knobs"]["overall_minutes"]*60:
        raise ValueError("Study deadline exceeded")
    deps=check_inputs()
    prior=read(HERE/"prior_regression.json")
    equal(prior["status"],"passed","prior-stage regression")
    methods=config["methods"]
    ids={f"{s}-{m}" for s in seeds for m in methods}
    for folder,suffix in (("traces",".jsonl.gz"),("resources",".json")):
        equal({x.name.removesuffix(suffix) for x in (out/folder).iterdir()},ids,"worker files")
    equal({x.name for x in (out/"checkpoints").iterdir()},ids,"worker checkpoint directories")
    totals=defaultdict(Counter)
    counts=Counter()
    distributions={}
    source_levels={}
    archives={}
    for seed in seeds:
        opportunities=set()
        for method in methods:
            result,opp,checkpoints,first,n=worker(out,config,seed,method,totals)
            opportunities.add(opp)
            counts.update(result)
            source_levels[seed,method]=first,n
            worker_name=f"{seed}-{method}"
            archives[f"traces/{worker_name}.jsonl.gz"]=digest(out/"traces"/(worker_name+".jsonl.gz"))
            archives[f"resources/{worker_name}.json"]=digest(out/"resources"/(worker_name+".json"))
            archives.update({f"checkpoints/{worker_name}/{k}.pkl":v for k,v in checkpoints.items()})
        equal(len(opportunities),1,"identical private and public work orders across arms")
        distributions[seed]=opportunities.pop()
        print(f"Replayed workbench world {len(distributions)}/{len(seeds)}",flush=True)
    gates=check_numbers(read(out/"summary.json"),totals,config,seeds,source_levels)
    composed=sum(totals[s,"baby","composition"]["origin_composed"] for s in seeds)
    result=dict(status="passed",commit=manifest["commit"],counts=dict(counts),registered_gates=gates,
          source_sha256=manifest["source_sha256"],base_regression_sha256=digest(HERE/"prior_regression.json"),
          paired_worlds=distributions,asset_sha256=archives,summary_sha256=digest(out/"summary.json"),
          composition_replays_with_two_distinct_original_acquisitions=composed,
          deployed_imports=deps, frozen_evaluation_checked_per_episode=True,
          detached_primitive_replay=True,restored_full_states=True,independently_recomputed_intervals=True,
          wall_s=time.monotonic()-clock,cpu_s=time.process_time()-cpu)
    temp=out/"audit.json.tmp"
    temp.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf8")
    temp.replace(out/"audit.json")
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    print(check(parser.parse_args().out)["status"])
