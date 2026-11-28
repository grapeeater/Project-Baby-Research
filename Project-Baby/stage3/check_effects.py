"""Independent reconstruction of all paired intervention trajectories from public inputs."""
from collections import Counter
from copy import deepcopy
import json
from math import isclose
import time

from .policy import Controller
from .study import save
from .world import World


def reference_step(policy, ep, block_purchases=False):
    task = ep.task
    badge, reason = policy.begin(task)
    purchases, received = [], []
    if badge is not None and not block_purchases:
        passed = ep.probe(badge)
        policy.observe(badge,passed)
        purchases.append(badge)
        received.append(passed)
        second, _ = policy.second(task,badge,passed)
        if second is not None:
            passed = ep.probe(second)
            policy.observe(second,passed)
            purchases.append(second)
            received.append(passed)
    action, _ = policy.route(task)
    used = task.options[action]
    ok, _ = ep.execute(action)
    policy.observe(used.badge,ok)
    costs = used.fee + sum(task.probe_fee for b in purchases)
    net = (task.reward if ok else 0.) - costs
    policy.finish(net/task.reward)
    return dict(route=used.badge,tests=purchases,received=received,net=net,strategy=reason["strategy"],
                value=ep.probabilities[used.badge]-costs/task.reward)


def close(a,b):
    if not isclose(a,b,abs_tol=1e-9):
        raise ValueError(f"Mismatched intervention score {a} vs {b}")


def check(out):
    wall,cpu = time.monotonic(), time.process_time()
    data=json.loads((out/"effects.json").read_text(encoding="utf8"))
    manifest=json.loads((out/"manifest.json").read_text(encoding="utf8"))
    by_key={(x["seed"],x["domain"],x["condition"],x["job"]):x for x in data["samples"]}
    if len(by_key)!=len(data["samples"]):
        raise ValueError("Duplicate effect")
    count=executions=0
    totals={h:Counter() for h in (1,4,12)}
    for seed in manifest["seeds"]:
        p=manifest["protocol"]
        world=World(seed)
        source=Controller("baby",p["policy_seed"])
        for i in range(p["source_jobs"]):
            reference_step(source,world.round("parcel","source",i))
            executions+=1
        for domain in p["domains"]:
            for cond in p["conditions"]:
                current=deepcopy(source)
                selected=set()
                for i in range(p["jobs"]):
                    eligible=i//32 not in selected and i+12<=p["jobs"]
                    before=deepcopy(current) if eligible else None
                    actual=reference_step(current,world.round(domain,cond,i))
                    executions+=1
                    if not (eligible and actual["tests"]):
                        continue
                    selected.add(i//32)
                    row=by_key.pop((seed,domain,cond,i))
                    if (actual["tests"],actual["received"],actual["strategy"]) != (row["probes"],row["outcomes"],row["strategy"]):
                        raise ValueError("Wrong intervention trigger")
                    close(row["paid"],world.round(domain,cond,i).task.probe_fee*len(actual["tests"]))
                    factual_branch=deepcopy(current)
                    net_a=net_b=value_a=value_b=0.
                    changed=0
                    if len(row["choices"])!=12:
                        raise ValueError("Missing intervention choices")
                    for offset,c in enumerate(row["choices"]):
                        index=i+offset
                        if offset:
                            actual=reference_step(factual_branch,world.round(domain,cond,index))
                            executions+=1
                        alt=reference_step(before,world.round(domain,cond,index),block_purchases=offset==0)
                        executions+=1
                        for role,item in (("actual",actual),("alternative",alt)):
                            if (item["route"],item["tests"],index)!=(c[role+"_route"],c[role+"_tests"],c["job"]):
                                raise ValueError("Removed-test fork failed independent choice replay")
                            close(item["net"],c[role+"_net"])
                        changed+=int(actual["route"]!=alt["route"] or offset>0 and actual["tests"]!=alt["tests"])
                        net_a+=actual["net"]
                        net_b+=alt["net"]
                        value_a+=actual["value"]
                        value_b+=alt["value"]
                        h=offset+1
                        if h in totals:
                            score=row["horizons"][str(h)]
                            for a,b in ((net_a,score["actual"]),(net_b,score["alternative"]),
                                  (net_a-net_b,score["difference"]),(value_a-value_b,score["expected_normalized_difference"])):
                                close(a,b)
                            diff=net_a-net_b
                            kind="tie" if abs(diff)<=1e-9 else "beneficial" if diff>0 else "harmful" if changed else "wasteful"
                            if (kind,changed)!=(score["classification"],score["changed_choices"]):
                                raise ValueError("Wrong intervention classification")
                            totals[h][kind]+=1
                    if row["classification"]!=kind:
                        raise ValueError("Wrong final effect classification")
                    count+=1
    if by_key or any(dict(c)!=data["by_horizon"][str(h)]["counts"] for h,c in totals.items()):
        raise ValueError("Intervention coverage discrepancy")
    result=dict(status="passed",effects=count,fully_revalued_horizons=count*3,
                replay_jobs=executions,wall_s=time.monotonic()-wall,cpu_s=time.process_time()-cpu)
    save(out/"effects_check.json",result)
    return result
