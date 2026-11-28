"""World-paired inference and evidence-backed composition scoring."""
from collections import defaultdict
import gzip
import json
from math import floor,ceil
from pathlib import Path
from random import Random
from statistics import fmean


def records(path):
    with gzip.open(path,"rt",encoding="utf8") as stream:
        for line in stream:
            yield json.loads(line)


def chains(row, procedures_only=False):
    """Three actual dial advances on the same station, with a single stored script."""
    stations=defaultdict(list)
    for t in row["steps"]:
        obj,button=t["action"]
        level=t["before"][obj]
        if t["after"][obj]==level+1:
            stations[obj].append((level,button,t["decision"]))
    found=[]
    for obj,seq in stations.items():
        if [x[0] for x in seq]!=[0,1,2]:
            continue
        if procedures_only:
            if not all(d.get("mode")=="procedure" and d.get("skill") is not None for _,_,d in seq):
                continue
            if len({str(d["skill"]) for _,_,d in seq})!=1:
                continue
        found.append((obj,tuple(x[1] for x in seq)))
    return found


def describe(rows):
    return dict(n=len(rows),success=fmean(x["success"] for x in rows),flawless=fmean(x["flawless"] for x in rows),
         score=fmean(x["score"] for x in rows),used=fmean(x["used"] for x in rows),
         optimal=fmean(x["optimal"] for x in rows),steps=sum(x["used"] for x in rows),
         successes=sum(x["success"] for x in rows),composed=fmean(x["composed"] for x in rows),
         procedure_actions=sum(t["decision"].get("mode")=="procedure" for x in rows for t in x["steps"]),
         expansions=sum(t["decision"].get("expanded",0) for x in rows for t in x["steps"]),
         unknown=sum(t["decision"].get("mode")=="explore" for x in rows for t in x["steps"]),
         decision_ns=sum(x["decision_ns"] for x in rows),update_ns=sum(x["update_ns"] for x in rows))


def percentile(values,p):
    k=(len(values)-1)*p
    return values[floor(k)]+(k-floor(k))*(values[ceil(k)]-values[floor(k)])


def summarize(out):
    manifest=json.loads((out/"manifest.json").read_text(encoding="utf8"))
    p,seeds=manifest["protocol"],manifest["seeds"]
    world_rows=[]
    groups={}
    for seed in seeds:
        for m in p["methods"]:
            batches=defaultdict(list)
            witnesses=defaultdict(set)
            source_steps=0
            first_skill=None
            for r in records(out/"traces"/f"{seed}-{m}.jsonl.gz"):
                phase=r["phase"]
                if phase=="source":
                    for j,step in enumerate(r["steps"],1):
                        if step["update"].get("discovered_skill") and first_skill is None:
                            first_skill=source_steps+j
                    source_steps+=r["used"]
                    if len(r["task"]["goals"])==1 and not r["task"]["links"] and r["success"]:
                        for obj,script in chains(r):
                            if obj in r["task"]["goals"]:
                                witnesses[script].add(r["episode"])
                required=set(r["task"]["goals"])
                for _ in r["task"]["attrs"]:
                    required.update(a for a,b in r["task"]["links"] if b in required)
                paths=[(obj,s,witnesses[s]) for obj,s in chains(r,True) if s in witnesses and obj in required]
                r["composed"]=r["success"] and any(
                    a!=b and sa!=sb and any(x!=y for x in ea for y in eb)
                    for a,sa,ea in paths for b,sb,eb in paths)
                batches[phase].append(r)
            for phase,arr in batches.items():
                one=describe(arr)
                groups[seed,m,phase]=one
                world_rows.append(dict(seed=seed,method=m,phase=phase,**one))
                if phase in ("change","source"):
                    for suffix,subset in (("_first8",arr[:8]),("_last8",arr[-8:])):
                        groups[seed,m,phase+suffix]=describe(subset)
                if phase=="source":
                    one["first_skill_interaction"]=first_skill
                    one["independent_source_scripts"]=len(witnesses)
    metrics=("success","flawless","score","used","optimal","composed")
    rates={}
    for m in p["methods"]:
        rates[m]={}
        for seed,method,phase in groups:
            if method!=m or phase in rates[m]:
                continue
            vals=[groups[s,m,phase] for s in seeds]
            rates[m][phase]={k:fmean(x[k] for x in vals) for k in metrics}
            rates[m][phase].update({k:sum(x[k] for x in vals) for k in ("n","steps","successes","procedure_actions","expansions","decision_ns","update_ns")})
        v=[groups[s,m,"source"] for s in seeds]
        points=[r["first_skill_interaction"] for r in v if r["first_skill_interaction"] is not None]
        rates[m]["source"].update(first_skill_mean=fmean(points) if points else None,worlds_with_skill=len(points),
                                  distinct_solo_scripts_mean=fmean(r["independent_source_scripts"] for r in v))
    rng=Random(p["knobs"]["bootstrap_seed"])
    draws=[rng.choices(range(len(seeds)),k=len(seeds)) for _ in range(p["knobs"]["bootstrap"])]
    def contrast(pairs):
        def est(ix):
            return min(sum(col[i] for i in ix)/len(ix) for col in pairs)
        values=sorted(est(ix) for ix in draws)
        return dict(effect=est(range(len(seeds))),interval=[percentile(values,.025),percentile(values,.975)])
    tests={}
    comparisons={}
    for phase in ("transfer","composition","conventional","change","retention_after"):
        comparisons[phase]={}
        for rival in [*p["controls"],"strongest","no_skills","conjunction","blank"]:
            rivals=p["controls"] if rival=="strongest" else [rival]
            cols=[]
            for metric in ("score","success","action_saving"):
                cols=[]
                for control in rivals:
                    col=[]
                    for s in seeds:
                        a,b=groups[s,"baby",phase],groups[s,control,phase]
                        col.append(1-a["used"]/b["used"] if metric=="action_saving" else a[metric]-b[metric])
                    cols.append(col)
                comparisons[phase].setdefault(rival,{})[metric]=contrast(cols)
    domains=("transfer","composition")
    primary=[comparisons[d]["strongest"] for d in domains]
    tests["heldout_mastery"]=all(rates["baby"][d]["success"]>=.9 and rates["baby"][d]["flawless"]>=.8 for d in domains)
    tests["material_advantage"]=(all(r["score"]["interval"][0]>=.03 for r in primary) or
        all(r["action_saving"]["interval"][0]>=.10 and r["success"]["interval"][0]>=-.02 for r in primary))
    tests["role_transfer"]=comparisons["transfer"]["conjunction"]["score"]["interval"][0]>0
    tests["independent_procedure_composition"]=rates["baby"]["composition"]["composed"]>=.5
    tests["change_mastery"]=rates["baby"]["change_last8"]["success"]>=.9 and rates["baby"]["change_last8"]["flawless"]>=.8
    retention=contrast([[groups[s,"baby","retention_after"]["score"]-groups[s,"baby","retention_before"]["score"] for s in seeds]])
    tests["retention"]=retention["interval"][0]>=-.03
    return dict(rates=rates,worlds=world_rows,comparisons=comparisons,retention=retention,
                gates=tests,performance_pass=all(tests.values()))
