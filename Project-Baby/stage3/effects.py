"""Matched interventions for analysis only. No result enters a controller."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import gzip
import json
from math import isclose
from pathlib import Path
import time

from .study import P, job, save, worker_policy
from .world import World

HORIZONS = (1,4,12)


def classify(difference, changed):
    if isclose(difference,0.,abs_tol=1e-9):
        return "tie"
    if difference>0:
        return "beneficial"
    return "harmful" if changed else "wasteful"


def alternative(world, before, rows, start):
    domain, case = rows[start]["domain"], rows[start]["condition"]
    actual = counter = expected = expected_counter = 0.
    paid_later = alternative_later = changed = changed_routes = 0
    sample = rows[start]
    horizons = {}
    choices = []
    for offset in range(max(HORIZONS)):
        i = start+offset
        r = rows[i]
        ep = world.round(domain, case, i)
        alt = job(before,ep,omit=offset==0)
        reward = ep.task.reward
        actual += r["net"]
        counter += alt["net"]
        expected += r["expected_fraction"]
        expected_counter += ep.probabilities[alt["route"]]-(alt["fee"]+alt["route_fee"])/reward
        if offset:
            paid_later += len(r["probes"])
            alternative_later += len(alt["probes"])
        route_changed = alt["route"]!=r["route"]
        changed_routes += int(route_changed)
        changed += int(route_changed or (offset>0 and alt["probes"]!=r["probes"]))
        choices.append(dict(job=i,actual_route=r["route"],alternative_route=alt["route"],
                 actual_tests=r["probes"],alternative_tests=alt["probes"],actual_net=r["net"],
                 alternative_net=alt["net"]))
        if offset+1 in HORIZONS:
            diff=actual-counter
            horizons[str(offset+1)] = dict(actual=actual,alternative=counter,difference=diff,
                  expected_normalized_difference=expected-expected_counter,changed_choices=changed,
                  changed_routes=changed_routes,later_tests_actual=paid_later,
                  later_tests_alternative=alternative_later, classification=classify(diff,changed))
    return dict(seed=sample["seed"],method="baby",domain=domain,condition=case,job=start,
                strategy=sample["strategy"],horizon=sample["horizon"],paid=sample["fee"],
                probes=sample["probes"],outcomes=sample["outcomes"],choices=choices,horizons=horizons,
                classification=horizons["12"]["classification"])


def run(out):
    tic, cpu = time.monotonic(),time.process_time()
    manifest=json.loads((out/"manifest.json").read_text(encoding="utf8"))
    samples=[]
    replay_jobs=0
    for seed in manifest["seeds"]:
        world=World(seed)
        rows_by_case=defaultdict(list)
        with gzip.open(out/"ledgers"/f"{seed}-baby.jsonl.gz","rt",encoding="utf8") as f:
            for line in f:
                row=json.loads(line)
                if row["condition"] in P["conditions"]:
                    rows_by_case[row["domain"],row["condition"]].append(row)
        source=worker_policy("baby")
        for i in range(P["source_jobs"]):
            job(source,world.round("parcel","source",i))
            replay_jobs+=1
        for (domain,case), rows in rows_by_case.items():
            agent=deepcopy(source)
            starts={}
            for i,r in enumerate(rows):
                if r["probes"] and i+max(HORIZONS)<=len(rows):
                    starts.setdefault(i//32,i)
            for i,r in enumerate(rows):
                if i in starts.values():
                    samples.append(alternative(world,deepcopy(agent),rows,i))
                    replay_jobs+=max(HORIZONS)
                got=job(agent,world.round(domain,case,i))
                replay_jobs+=1
                if (got["route"],got["probes"],got["net"])!=(r["route"],r["probes"],r["net"]):
                    raise ValueError("Intervention replay departed from the recorded trajectory")
    counts={}
    for h in map(str,HORIZONS):
        classes=Counter(x["horizons"][h]["classification"] for x in samples)
        total=sum(x["horizons"][h]["difference"] for x in samples)
        counts[h]=dict(counts=dict(classes),net_difference=total,average_difference=total/len(samples) if samples else None)
    result=dict(selection=P["effects"],samples=samples,by_horizon=counts,replay_jobs=replay_jobs,
                paid_examples=len(samples),counterfactual_jobs=len(samples)*max(HORIZONS),
                cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-tic)
    save(out/"effects.json",result)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    result=run(parser.parse_args().out.resolve())
    print(result["paid_examples"],result["by_horizon"])
