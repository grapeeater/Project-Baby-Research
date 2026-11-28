"""Registered inference with resampling at the independent-world level."""
import json
from random import Random
from statistics import fmean

from .analysis import percentile


def summarize(out):
    manifest=json.loads((out/"manifest.json").read_text(encoding="utf8"))
    p,seeds=manifest["protocol"],manifest["seeds"]
    vals={}
    groups={}
    comparisons={}
    gates={}
    rng=Random(p["bootstrap_seed"])
    draws=[rng.choices(range(len(seeds)),k=len(seeds)) for _ in range(p["bootstrap"])]
    def interval(cols):
        def estimate(ix):
            return min(sum(col[j] for j in ix)/len(ix) for col in cols)
        boot=sorted(estimate(ix) for ix in draws)
        return dict(effect=estimate(range(len(seeds))),interval=[percentile(boot,.025),percentile(boot,.975)])
    for f in p["families"]:
        groups[f]={}
        for m in p["methods"]:
            runs=[json.loads((out/"runs"/f"{s}-{f}-{m}.json").read_text(encoding="utf8")) for s in seeds]
            for s,r in zip(seeds,runs):
                vals[s,f,m]=r["metrics"]
            group={k:fmean(r["metrics"][k] for r in runs) for k in ("accuracy","joint","shortest","cost","distinct_goals")}
            group["alias"]=fmean(r["metrics"]["alias"] for r in runs) if f=="ternary" else None
            group["queries"]=sum(r["metrics"]["unique_query_count"] for r in runs)
            group["physical_training_units"]=sum(b["cost"] for r in runs for b in r["boards"])
            group["correct_predictions"]=sum(row["predicted"]==row["actual"] for r in runs for row in r["predictions"])
            group["predictions"]=sum(len(r["predictions"]) for r in runs)
            group["solved"]=sum(g["success"] for r in runs for g in r["goals"])
            group["goals"]=sum(len(r["goals"]) for r in runs)
            group["shortest_solved"]=sum(g["shortest"] for r in runs for g in r["goals"])
            strict=[g for r in runs for g in r["goals"] if g["strict_joint"]]
            group["strict_goals"]=len(strict)
            group["strict_solved"]=sum(g["success"] for g in strict)
            group["random_word_success"]=fmean(g["random_success"] for r in runs for g in r["goals"])
            group["aliases_tested"]=sum(len(r["aliases"]) for r in runs)
            group["aliases_correct"]=sum(a["correct"] for r in runs for a in r["aliases"])
            long_pairs=[a for r in runs for a in r["aliases"] if a["out_of_menu"]]
            group["long_alias_pairs"]=len(long_pairs)
            group["long_alias_correct"]=sum(a["correct"] for a in long_pairs)
            group["cpu_s"]=sum(r["resources"]["cpu_s"] for r in runs)
            group["max_bytes"]=max(r["resources"]["peak_learned_bytes"] for r in runs)
            groups[f][m]=group
        comparisons[f]={}
        for rival in p["controls"]+["strongest"]:
            rivals=p["controls"] if rival=="strongest" else [rival]
            contrasts={}
            for field in ("accuracy","joint","cost_saving"):
                cols=[]
                for control in rivals:
                    col=[]
                    for seed in seeds:
                        a,b=vals[seed,f,"residual"],vals[seed,f,control]
                        col.append(1-a["cost"]/b["cost"] if field=="cost_saving" else a[field]-b[field])
                    cols.append(col)
                contrasts[field]=interval(cols)
            comparisons[f][rival]=contrasts
        baby=groups[f]["residual"]
        gates[f+"_mastery"]=baby["accuracy"]>=.90 and baby["joint"]>=.90 and baby["shortest"]>=.80
    primary=[comparisons[f]["strongest"] for f in p["families"]]
    gates["material_advantage"]=(all(r["accuracy"]["interval"][0]>=.03 and r["joint"]["interval"][0]>=.03 for r in primary)
          or all(r["cost_saving"]["interval"][0]>=.10 and r["accuracy"]["interval"][0]>=-.02
                 and r["joint"]["interval"][0]>=-.02 for r in primary))
    gates["aliases"]=groups["ternary"]["residual"]["alias"]>=.80
    tr=groups["ternary"]["residual"]
    gates["novel_aliases"]=tr["long_alias_pairs"]>=.8*tr["aliases_tested"] and tr["long_alias_correct"]>=.8*tr["long_alias_pairs"]
    return dict(groups=groups,comparisons=comparisons,gates=gates,performance_pass=all(gates.values()))
