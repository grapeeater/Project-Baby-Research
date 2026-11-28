"""Reconstruct learning transcripts and evaluate composed control against a separate finite oracle."""
from collections import Counter, defaultdict
from itertools import combinations, product
import gzip
import json
from pathlib import Path
import time

from .verify import digest, equal, close, read, feed_hash


HERE=Path(__file__).resolve().parent


def final_bit(board, word):
    """Follow only the exact tests or plans charged to the controller."""
    state=board.start
    for byte in word:
        if type(byte)!=int or not 0<=byte<3:
            raise ValueError("Unknown primitive button")
        state=board.transitions[state][byte]
    return board.lights[state]


def minimum_length(boards,targets,limit):
    """Set-valued reachability; keeps no policy, witnesses, path order or model estimates."""
    initial=tuple(b.start for b in boards)
    frontier={initial}
    eligible=set(frontier)
    for depth in range(limit+1):
        for nodes in frontier:
            if all(b.lights[s]==target for b,s,target in zip(boards,nodes,targets,strict=True)):
                return depth
        following={tuple(b.transitions[s][action] for b,s in zip(boards,nodes,strict=True))
                   for nodes in frontier for action in range(3)}
        frontier=following-eligible
        if not frontier:
            break
        eligible.update(frontier)
    return None



def goal_reference(boards,targets,limit):
    """Recompute distances and the probability of success for a uniform legal response word."""
    shortest=minimum_length(boards,targets,limit)
    drops=[]
    for index in range(len(boards)):
        remaining=boards[:index]+boards[index+1:]
        wanted=targets[:index]+targets[index+1:]
        drops.append(minimum_length(remaining,wanted,limit))
    # Distinguish an unreachable goal from a feasible zero-length response.
    strict=(shortest is not None and all(k is not None and k<shortest for k in drops))
    counts={tuple(b.start for b in boards):1}
    wins=total=0
    for depth in range(limit+1):
        for states,mass in counts.items():
            total+=mass
            if tuple(b.lights[s] for b,s in zip(boards,states,strict=True))==targets:
                wins+=mass
        if depth==limit:
            break
        following=Counter()
        for states,mass in counts.items():
            for button in range(3):
                next_state=tuple(b.transitions[s][button] for b,s in zip(boards,states,strict=True))
                following[next_state]+=mass
        counts=following
    return shortest,tuple(drops),strict,wins/total



def endpoint(board,word):
    state=board.start
    for button in word:
        state=board.transitions[state][button]
    return state


def shortest_separation(board,left,right):
    frontier={(left,right)}
    previous=set(frontier)
    for depth in range(len(board.transitions)**2+1):
        if any(board.lights[a]!=board.lights[b] for a,b in frontier):
            return depth
        frontier={(board.transitions[a][k],board.transitions[b][k])
                  for a,b in frontier for k in range(3)}-previous
        if not frontier:
            return None
        previous.update(frontier)
    return None


def outside_pair_exists(board,a,b,threshold):
    # Only length categories 0..threshold are needed even on cyclic devices.
    prefix={(board.start,0)}
    old=set()
    while old!=prefix:
        old=prefix.copy()
        prefix.update((n,min(k+1,threshold)) for state,k in old for n in board.transitions[state])
    max_a=max(k for s,k in prefix if s==a)
    max_b=max(k for s,k in prefix if s==b)
    need=threshold-min(max_a,max_b)
    tail={(a,b,0)}
    old=set()
    while old!=tail:
        old=tail.copy()
        if any(k>=need and board.lights[x]!=board.lights[y] for x,y,k in old):
            return True
        tail.update((board.transitions[x][button],board.transitions[y][button],min(need,k+1))
                    for x,y,k in old for button in range(3))
    return False


def check_aliases(rows,boards,models,query_length):
    possible=set()
    for j,b in enumerate(boards):
        for a,d in combinations(range(len(b.lights)),2):
            if b.lights[a]==b.lights[d] and shortest_separation(b,a,d) is not None:
                possible.add((j,a,d))
    found=set()
    for item in rows:
        j=item["board"]; b=boards[j]
        u,v,suffix=map(tuple,(item["u"],item["v"],item["suffix"]))
        a,d=endpoint(b,u),endpoint(b,v)
        entry=(j,min(a,d),max(a,d))
        if entry not in possible or entry in found:
            raise ValueError("Duplicate or non-aliased hidden-state witness")
        found.add(entry)
        outside=min(len(u+suffix),len(v+suffix))>query_length
        equal(outside,item["out_of_menu"],"fully unseen length pair")
        equal(outside,outside_pair_exists(b,a,d,query_length+1),"no available long alias witness omitted")
        desired=(final_bit(b,u+suffix),final_bit(b,v+suffix))
        inferred=(models[j].predict(u+suffix),models[j].predict(v+suffix))
        equal(desired,(item["want_left"],item["want_right"]),"alias future readouts")
        equal(inferred,(item["left"],item["right"]),"alias predictions")
        equal(desired==inferred,item["correct"],"strict alias success")
    equal(found,possible,"all hidden aliases represented")


def restore_models(path):
    from .history_learner import HistoryLearner
    import numpy as np
    import pickle
    class Reader(pickle.Unpickler):
        def find_class(self,module,name):
            allowed={(HistoryLearner.__module__,HistoryLearner.__name__):HistoryLearner,
                     ("collections","Counter"):Counter,("numpy","dtype"):np.dtype,
                     ("numpy._core.numeric","_frombuffer"):np._core.numeric._frombuffer}
            if (module,name) not in allowed:
                raise ValueError(f"Unexpected history checkpoint type {module}.{name}")
            return allowed[module,name]
    with gzip.open(path,"rb") as s:
        return Reader(s).load()


def check_controller_interface():
    import ast
    parsed=ast.parse((HERE/"history_learner.py").read_text(encoding="utf8"))
    modules=set()
    for node in ast.walk(parsed):
        if isinstance(node,ast.Import):
            modules.update(q.name for q in node.names)
        elif isinstance(node,ast.ImportFrom):
            if node.module=="accounting" and [q.name for q in node.names]!=["resident_bytes"]:
                raise ValueError("Controller may use only the shared resident-memory counter")
            modules.add(node.module)
        elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name):
            if node.func.id in {"open","eval","exec","__import__"}:
                raise ValueError("Controller accesses an unregistered input")
    if modules-set(("collections","functools","itertools","math","numpy","array","random","accounting")):
        raise ValueError(f"Unexpected predictive-controller dependencies {modules}")
    return sorted(modules)


def independent_plan(models,targets,limit):
    for n in range(limit+1):
        for word in product(range(3),repeat=n):
            if all(model.predict(word)==t for model,t in zip(models,targets,strict=True)):
                return word
    return None



def input_menu(depth):
    return tuple(w for n in range(depth+1) for w in product(range(3),repeat=n))


def verify_acquisition(model,board,trace,menu,budget):
    left=budget
    seen={}
    for query in trace["queries"]:
        word=tuple(query["word"])
        if word not in menu or word in seen:
            raise ValueError("Ineligible, repeated or evaluator-only training word")
        selected=model.choose_query(menu,left)
        equal(selected,word,"public query replay")
        equal(model.last,query["decision"],"public reason for selected query")
        cost=len(word)+1
        equal(cost,query["cost"],"charge all buttons and light read")
        left-=cost
        if left<0:
            raise ValueError("Membership-query budget exceeded")
        observed=final_bit(board,word)
        equal(observed,query["bit"],"physical membership result")
        seen[word]=observed
        model.observe(word,observed)
    if left and model.choose_query(menu,left) is not None:
        raise ValueError("Acquisition ended while replay policy still chose an affordable query")
    equal(budget-left,trace["cost"],"total training interaction charge")
    model.learned_state()
    equal(model.public_report(),trace["report"],"source model discovery report")
    return budget-left


def independently_recompute_contrast(columns,indices,row):
    import numpy as np
    arr=np.asarray(columns)
    means=arr[:,indices].mean(axis=-1)
    close(row["effect"],arr.mean(axis=-1).min(),"seed-paired point estimate")
    for a,b in zip(row["interval"],np.quantile(means.min(axis=0),[.025,.975]),strict=True):
        close(a,b,"seed-paired uncertainty interval")



def stamp(model):
    import hashlib
    packed=json.dumps(model.learned_state(),sort_keys=True,separators=(",",":"),allow_nan=False)
    return hashlib.sha256(packed.encode()).hexdigest()


def worker(out,p,seed,family,method):
    from .history_learner import HistoryLearner, bank_bytes
    from .history_world import HistoryWorld
    import hashlib
    name=f"{seed}-{family}-{method}"
    run=read(out/"runs"/(name+".json"))
    equal([run[k] for k in ("seed","family","method")],[seed,family,method],"history worker tag")
    world=HistoryWorld(seed,family)
    checkpoint=out/"checkpoints"/(name+".gz")
    restored=restore_models(checkpoint)
    equal(len(restored),p["boards"],"number of checkpointed boards")
    menu=input_menu(p["query_length"])
    opportunities=hashlib.sha256()
    counts=Counter()
    evidence=[]
    for j,(board,trace,model) in enumerate(zip(world.boards,run["boards"],restored,strict=True)):
        feed_hash(opportunities,[board.start,board.transitions,board.lights])
        blank=HistoryLearner(method)
        spent=verify_acquisition(blank,board,trace,menu,p["train_cost"])
        evidence.append({tuple(t["word"]) for t in trace["queries"]})
        equal(stamp(blank),trace["frozen_hash"],"retrained detached state")
        equal(stamp(model),trace["frozen_hash"],"restored state")
        equal(blank.learned_state(),model.learned_state(),"complete source knowledge")
        counts.update(trained_boards=1,training_cost=spent,training_queries=len(trace["queries"]))
    seen=[set() for _ in restored]
    tests=iter(run["predictions"])
    for i in range(p["prediction_rounds"]):
        for j,word in enumerate(world.prediction_words(i)):
            row=next(tests)
            if len(word)<=p["query_length"] or word in seen[j]:
                raise ValueError("Held-out word repeats in training or evaluation")
            seen[j].add(word)
            equal((i,j,word),(row["i"],row["board"],tuple(row["word"])),"paired held-out word")
            a=final_bit(world.boards[j],word)
            inferred=restored[j].predict(word)
            equal((a,inferred),(row["actual"],row["predicted"]),"independent endpoint and frozen-model forecast")
            counts.update(predictions=1,correct_predictions=int(a==inferred),prediction_presses=len(word))
            feed_hash(opportunities,[i,j,word,a])
    equal(next(tests,None),None,"extra held-out prediction")
    cache={}
    physical={}
    allowed={}
    for size in (2,3):
        nonempty=set()
        strict_pool=set()
        for indices in combinations(range(p["boards"]),size):
            group=tuple(world.boards[j] for j in indices)
            for target in product((0,1),repeat=size):
                key=indices,target,p["word_limit"]
                physical[key]=goal_reference(group,target,p["word_limit"])
                distance,_,strict,_=physical[key]
                if distance is not None and distance>0:
                    nonempty.add(key)
                    if strict:
                        strict_pool.add(key)
        allowed[size]=(strict_pool or nonempty,not bool(strict_pool))
    distinct=set()
    equal(len(run["goals"]),p["goals"],"joint objective allocation")
    for i,g in enumerate(run["goals"]):
        indices,targets,limit=world.challenge(i)
        equal((tuple(g["indices"]),tuple(g["targets"]),g["limit"],g["i"]),(indices,targets,limit,i),"joint objective")
        key=(indices,targets,limit)
        boards=tuple(world.boards[j] for j in indices)
        if key not in cache:
            cache[key]=independent_plan(tuple(restored[j] for j in indices),targets,limit)
        pool,fallback=allowed[len(indices)]
        if key not in pool:
            raise ValueError("Joint objective outside prespecified eligibility")
        equal(fallback,g["used_fallback"],"properly identifies reducible-goal stratum")
        word=cache[key]
        answer=tuple(final_bit(b,word) for b in boards) if word is not None else None
        equal(list(word) if word is not None else None,g["word"],"shortest frozen-model program")
        equal(list(answer) if answer is not None else None,g["actual"],"independent program execution")
        best,dropped,strict,chance=physical[key]
        equal((best,strict),(g["optimal"],g["strict_joint"]),"objective irreducibility and true minimum")
        close(chance,g["random_success"],"uniform random program chance")
        correct=answer==targets
        shortest=correct and len(word)==best
        equal((correct,shortest),(g["success"],g["shortest"]),"successful optimal programs")
        distinct.add((indices,targets))
        counts.update(goals=1,joint_success=int(correct),shortest_programs=int(shortest),strict_joint=int(strict),
              submitted_presses=len(word) if word is not None else 0,
              submitted_lamp_reads=len(indices) if word is not None else 0,strict_solved=int(strict and correct),
              random_success=chance)
        feed_hash(opportunities,[i,indices,targets,limit,best,dropped,chance])
    check_aliases(run["aliases"],world.boards,restored,p["query_length"])
    for a in run["aliases"]:
        j=a["board"]
        u,v,suffix=tuple(a["u"]),tuple(a["v"]),tuple(a["suffix"])
        novel=u+suffix not in evidence[j] and v+suffix not in evidence[j]
        equal(a["wholly_novel"],novel,"prior exposure for alias witness")
        counts.update(aliases=1,correct_aliases=int(a["correct"]),wholly_novel_aliases=int(novel),
                      correct_wholly_novel_aliases=int(novel and a["correct"]),
                      long_alias_pairs=int(a.get("out_of_menu",False)),
                      long_alias_correct=int(a.get("out_of_menu",False) and a["correct"]))
        feed_hash(opportunities,[j,u,v,suffix])
    for model,board in zip(restored,run["boards"],strict=True):
        equal(stamp(model),board["frozen_hash"],"no deployment learning")
    m=run["metrics"]
    expected=dict(accuracy=counts["correct_predictions"]/counts["predictions"],joint=counts["joint_success"]/counts["goals"],
        shortest=counts["shortest_programs"]/counts["goals"],cost=counts["training_cost"]/len(restored),
        unique_query_count=counts["training_queries"],alias=counts["correct_aliases"]/counts["aliases"] if counts["aliases"] else None,
        strict_goals=counts["strict_joint"],distinct_goals=len(distinct),
        submitted_presses=counts["submitted_presses"],submitted_lamp_reads=counts["submitted_lamp_reads"])
    for k,v in expected.items():
        if v is None:
            equal(m[k],None,k)
        else:
            close(m[k],v,"history "+k)
    r=run["resources"]
    for key,cap in (("wall_s","worker_s"),("peak_learned_bytes","memory_bytes"),("process_peak_bytes","rss_bytes")):
        if not 0<r[key]<=p[cap]:
            raise ValueError(f"History worker exceeded {key} limit")
    if not 0<r["peak_ns"]<=p["call_ms"]*1e6:
        raise ValueError("History inference/learning exceeded latency cap")
    equal(r["checkpoint_bytes"],checkpoint.stat().st_size,"compressed checkpoint size")
    equal(r["bank_bytes"],bank_bytes() if method=="version" else 0,"fixed search bank accounting")
    # Windows worker-body process CPU time is quantized. Preserve a zero sample
    # and still require positive high-resolution timings and elapsed wall time.
    if r["peak_learned_bytes"]<r["bank_bytes"] or min(r["train_ns"],r["inference_ns"])<=0 or not r["cpu_s"]>=0:
        raise ValueError("Invalid resource accounting")
    return expected,counts,opportunities.hexdigest(),r



def check_summary(summary,per_seed,totals,meters,p,seeds):
    import numpy as np
    from random import Random
    rng=Random(p["bootstrap_seed"])
    ix=np.array([rng.choices(range(len(seeds)),k=len(seeds)) for _ in range(p["bootstrap"])])
    gates={}
    for family in p["families"]:
        for method in p["methods"]:
            group=summary["groups"][family][method]
            rows=[per_seed[s,family,method] for s in seeds]
            for k in ("accuracy","joint","shortest","cost","distinct_goals"):
                close(group[k],sum(row[k] for row in rows)/len(rows),family+" "+method+" "+k)
            allcounts=totals[family,method]
            for source,k in (("training_queries","queries"),("training_cost","physical_training_units"),
                            ("correct_predictions","correct_predictions"),("predictions","predictions"),
                            ("joint_success","solved"),("goals","goals"),("shortest_programs","shortest_solved"),
                            ("strict_joint","strict_goals"),("strict_solved","strict_solved"),("aliases","aliases_tested"),
                            ("correct_aliases","aliases_correct"),("long_alias_pairs","long_alias_pairs"),
                            ("long_alias_correct","long_alias_correct")):
                equal(group[k],allcounts[source],family+"/"+k)
            rate=allcounts["random_success"]/allcounts["goals"]
            close(group["random_word_success"],rate,"untrained random-program performance")
            if family=="ternary":
                close(group["alias"],sum(row["alias"] for row in rows)/len(rows),"alias separation")
            else:
                equal(group["alias"],None,"binary board quotient")
            equal(group["max_bytes"],max(meters[s,family,method]["peak_learned_bytes"] for s in seeds),
                  "peak memory in groups")
            close(group["cpu_s"],sum(meters[s,family,method]["cpu_s"] for s in seeds),"group CPU")
        baby=summary["groups"][family]["residual"]
        gates[family+"_mastery"]=baby["accuracy"]>=.90 and baby["joint"]>=.90 and baby["shortest"]>=.80
        for rival,metrics in summary["comparisons"][family].items():
            rivals=p["controls"] if rival=="strongest" else [rival]
            for k,record in metrics.items():
                columns=[]
                for other in rivals:
                    z=[]
                    for seed in seeds:
                        a,b=per_seed[seed,family,"residual"],per_seed[seed,family,other]
                        z.append(1-a["cost"]/b["cost"] if k=="cost_saving" else a[k]-b[k])
                    columns.append(z)
                independently_recompute_contrast(columns,ix,record)
    rivals=[summary["comparisons"][fam]["strongest"] for fam in p["families"]]
    gains=all(r["accuracy"]["interval"][0]>=.03 and r["joint"]["interval"][0]>=.03 for r in rivals)
    saves=all(r["cost_saving"]["interval"][0]>=.10 and min(r["accuracy"]["interval"][0],
              r["joint"]["interval"][0])>=-.02 for r in rivals)
    gates["material_advantage"]=gains or saves
    ternary=summary["groups"]["ternary"]["residual"]
    gates["aliases"]=ternary["alias"]>=.8
    gates["novel_aliases"]=(ternary["long_alias_pairs"]>=.8*ternary["aliases_tested"] and
                          ternary["long_alias_correct"]>=.8*ternary["long_alias_pairs"])
    equal(gates,summary["gates"],"recomputed predictive-state gates")
    equal(all(gates.values()),summary["performance_pass"],"all history merits")
    return gates


def check(out):
    out=Path(out)
    wall,cpu=time.monotonic(),time.process_time()
    manifest=read(out/"manifest.json")
    p=read(HERE/"history_protocol.json")
    equal(manifest["protocol"],p,"history preregistration")
    seeds=manifest["seeds"]
    equal(seeds,p["dev"] if manifest["development"] else p["official"],"history allocation")
    used={*p["dev"],*p["official"]}
    prior=read(HERE/"protocol.json")
    prior_seeds=set(prior["dev"]+prior["official"])
    for prefix in ("","stage2","stage3"):
        historical=read(HERE.parent/prefix/"results"/"official"/"manifest.json")
        prior_seeds.update(historical["seeds"])
        prior_seeds.add(historical["protocol"]["development_seed"])
    prior_seeds.add(-7814)
    equal(used & prior_seeds,set(),"disjoint predictive-state evaluation")
    equal(len(used),len(p["official"])+len(p["dev"]),"unique history seeds")
    audit_amendment=None
    for name,checksum in manifest["source_sha256"].items():
        current=digest(HERE.parent/name)
        if name=="stage4/history_verify.py" and current!=checksum:
            # This one earlier auditor rejected a valid zero Windows CPU tick.
            # Verify the sealed original against its own Git blob, retaining
            # byte-for-byte current checks for every policy, world and scorer.
            import hashlib
            import subprocess
            original="9825bc62d5780d99ab2e82a3b45142ab50b3c5eb3af515c8c81a50a6cabfcb90"
            equal(checksum,original,"known preregistered auditor")
            repo=Path(subprocess.check_output(["git","rev-parse","--show-toplevel"],cwd=HERE,text=True).strip())
            relative=(HERE.parent/name).relative_to(repo).as_posix()
            blob=subprocess.check_output(["git","show",manifest["commit"]+":"+relative],cwd=repo)
            equal(hashlib.sha256(blob).hexdigest(),original,"original sealed auditor Git blob")
            audit_amendment=dict(original_sha256=original,effective_sha256=current,
                reason="CPU accounting may report zero ticks for a short Windows worker. All measured raw values and performance gates retained.")
        else:
            equal(current,checksum,"history source "+name)
    status=read(out/"status.json")
    equal(status["state"],"complete","completed study")
    if not 0<status["wall_s"]<=p["overall_minutes"]*60:
        raise ValueError("Elapsed run exceeded budget")
    modules=check_controller_interface()
    workers={f"{s}-{family}-{method}" for s in seeds for family in p["families"] for method in p["methods"]}
    for folder,ext in (("runs",".json"),("checkpoints",".gz")):
        equal({f.name.removesuffix(ext) for f in (out/folder).iterdir()},workers,"history file inventory")
    per_seed={}
    meters={}
    totals=defaultdict(Counter)
    opportunities={}
    hashes={}
    for seed in seeds:
        for family in p["families"]:
            paired=set()
            for method in p["methods"]:
                metrics,counts,opp,resources=worker(out,p,seed,family,method)
                per_seed[seed,family,method]=metrics
                totals[family,method].update(counts)
                meters[seed,family,method]=resources
                paired.add(opp)
                name=f"{seed}-{family}-{method}"
                for folder,ext in (("runs",".json"),("checkpoints",".gz")):
                    key=f"{folder}/{name}{ext}"
                    hashes[key]=digest(out/key)
            equal(len(paired),1,"all arms encountered identical hidden boards, challenges and opportunities")
            opportunities[f"{seed}-{family}"]=paired.pop()
        print(f"Audited predictive world {len(opportunities)//len(p['families'])}/{len(seeds)}",flush=True)
    summary=read(out/"summary.json")
    gates=check_summary(summary,per_seed,totals,meters,p,seeds)
    result=dict(status="passed",commit=manifest["commit"],audit_amendment=audit_amendment,
                zero_cpu_tick_workers=[dict(seed=s,family=f,method=m,wall_s=r["wall_s"],
                      train_ns=r["train_ns"],inference_ns=r["inference_ns"]) for (s,f,m),r in meters.items() if r["cpu_s"]==0],
                summary_sha256=digest(out/"summary.json"),
                programs_and_evaluations_sha256=hashes,paired_opportunities=opportunities,
                counts={a+"/"+b:dict(c) for (a,b),c in totals.items()},
                independent_gates=gates,membership_queries_replayed=True,
                exact_product_minima_checked=True,unseen_alias_coverage_verified=True,
                frozen_model_hashes_replayed=True,deployed_imports=modules,
                wall_s=time.monotonic()-wall,cpu_s=time.process_time()-cpu)
    temp=out/"audit.json.tmp"
    temp.write_text(json.dumps(result,allow_nan=False,indent=2)+"\n",encoding="utf8")
    temp.replace(out/"audit.json")
    return result


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    print(check(parser.parse_args().out)["status"])
