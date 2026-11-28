"""Audit a completed experiment using a detached, public-only policy replay."""
import argparse
import ast
from collections import Counter, OrderedDict, defaultdict
from dataclasses import asdict, dataclass
import gzip
import hashlib
from math import isclose
from pathlib import Path
import pickle
from random import Random
import time

from .study import P, ROOT, branches, branch_key, save, worker_policy
from .world import World
from stage2.public import Option
from stage2.policy import Policy as StageTwo, Evidence
from .policy import Controller, Prospect, Ridge
import numpy as np


@dataclass(frozen=True, slots=True)
class DetachedTask:
    """These four fields are the complete work order passed to the replay."""
    options: tuple
    probe_fee: float
    reward: float
    cue: str


def read(path):
    import json
    return json.loads(path.read_text(encoding="utf8"))


def encoded(value):
    import json
    return json.dumps(value, separators=(",",":"),allow_nan=False).encode()


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def equal(a,b,label):
    if a==b or (isinstance(a,float) and isinstance(b,(int,float)) and isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)):
        return
    raise ValueError(f"Audit disagreement in {label}: {str(a)[:250]} versus {str(b)[:250]}")


class CheckpointReader(pickle.Unpickler):
    def find_class(self, module, name):
        allowed = {("stage3.policy","Controller"):Controller, ("stage3.policy","Ridge"):Ridge,
                   ("stage3.policy","Prospect"):Prospect, ("stage2.policy","Policy"):StageTwo,
                   ("stage2.policy","Evidence"):Evidence, ("random","Random"):Random,
                   ("collections","OrderedDict"):OrderedDict, ("numpy","dtype"):np.dtype,
                   ("numpy._core.numeric","_frombuffer"):np._core.numeric._frombuffer}
        if (module,name) not in allowed:
            raise ValueError(f"Unexpected type in local checkpoint {module}.{name}")
        return allowed[module,name]


def restore(path):
    with path.open("rb") as f:
        return CheckpointReader(f).load()


def canonical(obj):
    """Compare full RNG, filter, fitted native arrays, metadata and counters."""
    if isinstance(obj,np.ndarray):
        return "ndarray",obj.dtype.str,obj.shape,obj.tobytes()
    if isinstance(obj,Random):
        return "rng",obj.getstate()
    if isinstance(obj,dict):
        return type(obj).__name__,tuple((k,canonical(v)) for k,v in obj.items())
    if isinstance(obj,(tuple,list)):
        return tuple(canonical(v) for v in obj)
    if hasattr(obj,"__dict__"):
        return type(obj).__name__,canonical(vars(obj))
    return obj


def replay(agent, tr, ep):
    """Generate decisions only from detached menu and actually purchased feedback."""
    public = tr["public"]
    equal(set(public),{"options","probe_fee","reward","cue"},"public fields")
    task = DetachedTask(tuple(Option(**o) for o in public["options"]),public["probe_fee"],
                        public["reward"],public["cue"])
    equal(asdict(task),asdict(ep.task),"detached task")
    tag=(tr["seed"],tr["method"],tr["domain"],tr["condition"],tr["job"])
    first,first_reason=agent.begin(task)
    equal(first_reason,tr["first_reason"],(tag,"first reasoning"))
    equal(first_reason["strategy"],tr["strategy"],(tag,"selected routine"))
    equal(first_reason["horizon"],tr["horizon"],(tag,"selected horizon"))
    samples=[]
    def observe(badge,passed):
        initial=agent.belief(badge)
        updates=agent.observe(badge,passed)
        samples.append(dict(badge=badge,before=initial,after=agent.belief(badge),passed=passed,revisions=updates))
    probes,results=[],[]
    def test(badge):
        value=ep.probe(badge)
        equal(value,ep._bench[badge],(tag,"physical diagnostic"))
        probes.append(badge)
        results.append(value)
        observe(badge,value)
        return value
    second_reason=None
    if first is not None:
        outcome=test(first)
        second,second_reason=agent.second(task,first,outcome)
        if second is not None:
            test(second)
    equal(probes,tr["probes"],(tag,"paid actions"))
    equal(results,tr["outcomes"],(tag,"paid feedback"))
    equal(second_reason,tr["second_reason"],(tag,"conditional test reasoning"))
    index,route_reason=agent.route(task)
    chosen=task.options[index]
    equal(chosen.badge,tr["route"],(tag,"chosen route"))
    equal(route_reason,tr["route_reason"],(tag,"route reasoning"))
    success,physical=ep.execute(index)
    equal(success,ep._correct[chosen.badge],(tag,"physical execution"))
    equal(success,tr["success"],(tag,"success"))
    equal(physical,tr["details"],(tag,"physical effects"))
    fee=len(probes)*task.probe_fee
    net=float(success)*task.reward-chosen.fee-fee
    equal(fee,tr["fee"],(tag,"paid fee"))
    equal(fee,tr["paid"],(tag,"paid fee alias"))
    equal(net,tr["net"],(tag,"own net reward"))
    equal(chosen.fee,tr["route_fee"],(tag,"route fee"))
    observe(chosen.badge,success)
    equal(samples,tr["changes"],(tag,"observation updates"))
    equal(agent.finish(net/task.reward),tr["learning"],(tag,"credit on actual realized return"))
    return ep.probabilities[chosen.badge]-(chosen.fee+fee)/task.reward


def _worker(out, seed, method, totals, checkpoint_hashes, p):
    import json
    name=f"{seed}-{method}"
    directory=out/"checkpoints"/name
    expected={branch_key(d,l)+".pkl" for d,l,*_ in branches()}
    equal({f.name for f in directory.glob("*.pkl")},expected,name+" checkpoint inventory")
    behavior=hashlib.sha256()
    opportunity=hashlib.sha256()
    counts=Counter()
    bytes_sum=0
    world=World(seed)
    with gzip.open(out/"ledgers"/(name+".jsonl.gz"),"rt",encoding="utf8") as ledger, gzip.open(
            out/"traces"/(name+".jsonl.gz"),"rt",encoding="utf8") as trace:
        for d,label,condition,length,parent in branches():
            agent=worker_policy(method) if parent is None else restore(directory/(parent+".pkl"))
            counts["resumed_branches"]+=int(parent is not None)
            if method=="transfer_reset" and label in p["conditions"]:
                agent.reset_strategy()
            block_return=0.
            for i in range(length):
                t,r=json.loads(next(trace)),json.loads(next(ledger))
                tag=(seed,method,d,label,i)
                equal(tuple(t[k] for k in ("seed","method","domain","condition","job")),tag,"trace identity")
                for k,v in r.items():
                    if k in t and k!="changes":
                        equal(v,t[k],(tag,k))
                ep=world.round(d,condition,i)
                equal(r["q"],ep.probabilities,(tag,"private probabilities"))
                equal(r["target"],ep.target_badge,(tag,"private target"))
                equal(r["changes"],list(ep.change_points),(tag,"private onsets"))
                opportunity.update(encoded([d,label,i,[asdict(ep.task),ep.probabilities,ep._correct,ep._bench]]))
                expected_value=replay(agent,t,ep)
                equal(expected_value,r["expected_fraction"],(tag,"expected reward"))
                block_return+=r["net"]/ep.task.reward
                if (i+1)%p["block"]==0:
                    equal(block_return/p["block"],t["learning"]["block_return"],(tag,"independent block return"))
                    counts["completed_blocks"]+=1
                    block_return=0.
                else:
                    equal(t["learning"]["updated"],False,(tag,"premature block update"))
                for k in ("decision_ns","learn_ns"):
                    if t[k]<0:
                        raise ValueError(f"Negative time at {tag}")
                    counts[k]+=t[k]
                if t["decision_ns"]+t["learn_ns"]>p["job_ms"]*1e6 or r["learned_bytes"]>p["memory"]:
                    raise ValueError(f"Per-job ceiling exceeded at {tag}")
                behavior.update(encoded([t[k] for k in ("domain","condition","job","strategy","horizon",
                    "probes","outcomes","route","success","net")]))
                bucket=totals[seed,method,d,label]
                bucket.update(jobs=1, expected=expected_value, early=expected_value if i<32 else 0.,
                              successes=int(t["success"]), net=t["net"], fees=t["fee"],
                              probes=len(t["probes"]), doubled=int(len(t["probes"])==2))
                counts["jobs"]+=1
                counts["diagnostics"]+=len(t["probes"])
                counts["production_ticks"]+=t["details"]["production_ticks"]
                counts["two_test_jobs"]+=int(len(t["probes"])==2)
            if label=="source":
                source_digest=behavior.hexdigest()
            file=directory/(branch_key(d,label)+".pkl")
            restored=restore(file)
            equal(canonical(agent),canonical(restored),f"{name}/{file.name} restored full state")
            checkpoint_hashes[name+"/"+file.name]=sha(file)
            bytes_sum+=file.stat().st_size
            counts["restored_checkpoints"]+=1
        equal(next(ledger,None),None,name+" trailing scores")
        equal(next(trace,None),None,name+" trailing trace")
    meter=read(out/"resources"/(name+".json"))
    for key,value in (("jobs",counts["jobs"]),("decision_ns",counts["decision_ns"]),
                      ("learn_ns",counts["learn_ns"]),("checkpoint_bytes",bytes_sum),
                      ("behavior_digest",behavior.hexdigest()),("opportunity_digest",opportunity.hexdigest()),
                      ("source_digest",source_digest)):
        equal(meter[key],value,name+" "+key)
    for key,cap in (("peak_learned_bytes","memory"),("parked_peak_bytes","memory"),
                    ("process_peak_bytes","process_bytes"),("wall_s","worker_seconds")):
        if not 0<meter[key]<=p[cap]:
            raise ValueError(f"{name} invalid resource measurement {key}={meter[key]}")
    return counts,opportunity.hexdigest(),source_digest,meter


def check_stats(summary, totals, p, seeds):
    """Independent intervals from primary raw economic sums; no analysis imports."""
    rivals=("stage2_baby","stage2_adaptive","linucb")
    def field(s,m,d,c,k):
        r=totals[s,m,d,c]
        return r[k]/(32 if k=="early" else r["jobs"])
    def domain(s,m,d,k):
        return sum(field(s,m,d,c,k) for c in p["conditions"])/len(p["conditions"])
    rng=Random(p["bootstrap_seed"])
    indices=np.array([rng.choices(range(len(seeds)),k=len(seeds)) for _ in range(p["bootstrap_draws"])])
    def contrast(matrix,row):
        matrix=np.asarray(matrix)
        actual=matrix[:,0].mean()-matrix[:,1:].mean(axis=0).max()
        draws=matrix[indices,:].mean(axis=1)
        effects=draws[:,0]-draws[:,1:].max(axis=1)
        equal(row["effect"],float(actual),"paired point estimate")
        for expected,got in zip(np.quantile(effects,[.025,.975]),row["interval95"],strict=True):
            equal(float(expected),got,"paired world bootstrap")
    tested={}
    for row in summary["comparisons"]:
        d,control=row["domain"],row["control"]
        against=rivals if control=="strongest" else (control,)
        contrast([[domain(s,m,d,"expected") for m in ("baby",*against)] for s in seeds],row)
        if control=="strongest":
            tested[d+" material net advantage"]=row["interval95"][0]>=.01
            best=max(rivals,key=lambda m:sum(domain(s,m,d,"expected") for s in seeds))
            equal(best,row["strongest_point_control"],"strongest mean control")
            delta=sum(domain(s,"baby",d,"successes")-domain(s,best,d,"successes") for s in seeds)/len(seeds)
            equal(row["success_difference"],delta,"actual success difference")
            tested[d+" realized success noninferiority"]=delta>=-.02-1.e-12
        if control=="untrained":
            tested[d+" learned policy advantage"]=row["interval95"][0]>0
    for row in summary["retention"]:
        d=row["after_domain"]
        contrast([[field(s,"baby","parcel",key,"expected") for key in ("retention_"+d,"retention_before")]
                  for s in seeds],row)
        tested[d+" familiar-task retention"]=row["interval95"][0]>=-.03
    contrast([[domain(s,m,"stream","early") for m in ("baby","transfer_reset")] for s in seeds],summary["transfer"])
    tested["early strategy transfer"]=summary["transfer"]["interval95"][0]>0
    for row in summary["groups"]:
        subset=[totals[s,row["method"],row["domain"],row["condition"]] for s in seeds]
        for a,b in (("jobs","jobs"),("successes","successes"),("expected_total","expected"),
                    ("probe_fees","fees"),("net_total","net"),("probes","probes"),("two_test_jobs","doubled")):
            equal(row[a],sum(x[b] for x in subset),f"{row['method']} {row['condition']} group {a}")
    deployment={}
    for m in p["methods"]:
        deployment[m]=sum(r["expected"] for (s,meth,d,c),r in totals.items() if meth==m and not c.startswith("retention"))
        equal(summary["full_cost"][m]["normalized_expected_total"],deployment[m],"full-cost return")
    tested["source plus deployment return"]=deployment["baby"]>=max(deployment[m] for m in rivals)-1e-10
    tested["budget ceilings"]=True  # independently enforced above
    equal(tested,summary["decision"]["tests"],"advancement criteria")
    equal(all(tested.values()),summary["decision"]["advance"],"advancement verdict")
    return tested


def check(out):
    out=Path(out)
    started=time.monotonic()
    cpu=time.process_time()
    manifest=read(out/"manifest.json")
    status=read(out/"status.json")
    equal(status["state"],"complete","study completion")
    equal(manifest["protocol"],P,"protocol")
    for f,expected in manifest["source_sha256"].items():
        equal(sha(ROOT.parent/f),expected,"frozen source "+f)
    import_names=set()
    for node in ast.walk(ast.parse((ROOT/"policy.py").read_text(encoding="utf8"))):
        if isinstance(node,ast.Import):
            import_names.update(n.name for n in node.names)
        if isinstance(node,ast.ImportFrom):
            import_names.add(node.module)
    equal(import_names,{"random","math","numpy","stage2.policy"},"deployed imports")
    seeds=manifest["seeds"]
    equal(seeds,[P["development_seed"]] if manifest["development"] else P["worlds"],"registered seeds")
    prior_seeds=set()
    for old_path in (ROOT.parent/"results/official/manifest.json",ROOT.parent/"stage2/results/official/manifest.json"):
        prior=read(old_path)
        prior_seeds.update(prior["seeds"])
        prior_seeds.add(prior["protocol"]["development_seed"])
    allocation=[P["development_seed"],*P["worlds"]]
    equal(len(set(allocation)),len(allocation),"unique Stage III experimental units")
    equal(set(allocation)&prior_seeds,set(),"independence from prior seed allocations")
    workers={f"{s}-{m}" for s in seeds for m in P["methods"]}
    equal(status["workers"],len(workers),"completed worker count")
    equal(status["jobs_per_worker"],sum(b[3] for b in branches()),"completed worker length")
    if not 0<status["wall_s"]<=P["overall_minutes"]*60:
        raise ValueError("Overall job elapsed-time ceiling exceeded")
    for folder,suffix in (("traces",".jsonl.gz"),("ledgers",".jsonl.gz"),("resources",".json")):
        equal({x.name.removesuffix(suffix) for x in (out/folder).glob("*"+suffix)},workers,folder+" inventory")
    equal({x.name for x in (out/"checkpoints").iterdir() if x.is_dir()},workers,"checkpoint inventory")
    summary=read(out/"summary.json")
    paired={}
    source={}
    all_counts=Counter()
    totals=defaultdict(Counter)
    hashes={}
    ckpts={}
    peaks=defaultdict(Counter)
    for s in seeds:
        for m in P["methods"]:
            count,opportunity,src,meter=_worker(out,s,m,totals,ckpts,P)
            all_counts.update(count)
            tag=f"{s}-{m}"
            hashes[tag]=sha(out/"traces"/(tag+".jsonl.gz"))
            if s in paired:
                equal(opportunity,paired[s],"paired public/private opportunities")
            paired[s]=opportunity
            if m in ("baby","transfer_reset"):
                if s in source:
                    equal(src,source[s],"paired ablation source actions")
                source[s]=src
            for key in ("peak_learned_bytes","parked_peak_bytes","process_peak_bytes","replay_peak_bytes"):
                peaks[m][key]=max(peaks[m][key],meter[key])
        base_source=restore(out/"checkpoints"/f"{s}-baby"/"source.pkl")
        ablated_source=restore(out/"checkpoints"/f"{s}-transfer_reset"/"source.pkl")
        equal(canonical(base_source),canonical(ablated_source),"matched full state before transfer ablation")
        print(f"Audited {len(paired)}/{len(seeds)} worlds",flush=True)
    tests=check_stats(summary,totals,P,seeds)
    for m,metrics in peaks.items():
        for k,v in metrics.items():
            equal(v,summary["resources"][m][k],"resource peak "+m+" "+k)
    for dep in (ROOT/"regression.json",out/"prior_regression.json",out/"effects_check.json"):
        equal(read(dep)["status"],"passed",dep.name)
    report=dict(status="passed",commit=manifest["commit"],summary_sha256=sha(out/"summary.json"),
                verified_workers=len(workers),totals=dict(all_counts),ceiling_measurements=peaks,
                paired_opportunities_sha256=paired,source_ablation_sha256=source,trace_sha256=hashes,
                checkpoint_sha256=ckpts,independent_intervals=True,independent_gates=tests,
                restored_full_states=True,detached_public_replay=True,prior_regression_sha256=sha(ROOT/"regression.json"),
                effects_sha256=sha(out/"effects.json"),effects_check_sha256=sha(out/"effects_check.json"),
                run_prior_regression_sha256=sha(out/"prior_regression.json"),
                verified_fresh_seed_allocation=True,paired_full_source_states=True,cpu_s=time.process_time()-cpu,
                wall_s=time.monotonic()-started)
    save(out/"audit.json",report)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    print(check(parser.parse_args().out)["status"])
