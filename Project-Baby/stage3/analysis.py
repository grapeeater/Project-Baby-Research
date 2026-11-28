"""Registered economic comparisons on frozen Stage III ledgers, after decisions."""
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
import json
from math import ceil, floor, isclose
from pathlib import Path
from random import Random
from statistics import fmean


CONTROLS = ("stage2_baby", "stage2_adaptive", "linucb")
ABLATIONS = ("no_context", "one_step", "untrained", "transfer_reset")
RETENTION = ("retention_before", "retention_parcel", "retention_stream")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


@lru_cache(maxsize=3)
def _resamples(n, draws, seed):
    rng = Random(seed)
    return [rng.choices(range(n), k=n) for _ in range(draws)]


def quantile(sorted_values, p):
    at = (len(sorted_values)-1) * p
    i = floor(at)
    return sorted_values[i] + (at-i)*(sorted_values[ceil(at)]-sorted_values[i])


def comparison(rows, draws, seed):
    """Each row is one world. Reselect the strongest rival inside every draw."""
    if not rows or len(rows[0]) < 2 or draws < 1:
        raise ValueError("A paired comparison requires worlds, a rival and resamples")
    # Express the difference of means as the mean of paired differences.
    diffs = list(zip(*[[r[0]-v for v in r[1:]] for r in rows], strict=True))
    estimates = []
    n = len(rows)
    for ix in _resamples(n,draws,seed):
        estimates.append(min(sum(d[j] for j in ix)/n for d in diffs))
    estimates.sort()
    return dict(worlds=n, effect=min(fmean(v) for v in diffs),
                interval95=[quantile(estimates,.025), quantile(estimates,.975)])


def recovery(rows):
    """Current margins and old-law optimum are evaluated on the SAME posted menu."""
    points = rows[0]["changes"]
    events = []
    for start, end in zip(points, [*points[1:], len(rows)]):
        old = rows[start-1]["q"]
        eligible = []
        recovered_at = None
        for row in rows[start:end]:
            menu = row["public"]
            def values(law):
                return {o["badge"]: law[o["badge"]]-o["fee"]/menu["reward"] for o in menu["options"]}
            current, previous = values(row["q"]), values(old)
            first, second = sorted(current,key=current.get,reverse=True)
            if current[first]-current[second] < .10-1e-12 or previous[first]>=max(previous.values())-1e-12:
                continue
            eligible.append(first==row["route"])
            if recovered_at is None and len(eligible)>=5 and sum(eligible[-5:])>=4:
                recovered_at = row["job"]-start+1
        events.append(dict(seed=rows[0]["seed"], method=rows[0]["method"], domain=rows[0]["domain"],
                           onset=start, end=end, eligible_menus=len(eligible), evaluable=len(eligible)>=5,
                           lag=recovered_at, restricted_lag=recovered_at if recovered_at else end-start))
    return events


class Bucket:
    def __init__(self):
        self.c = Counter()
        self.decision_times = []
        self.learning_times = []
        self.learned_bytes = 0

    def add(self, row, length):
        menu = row["public"]
        reward, route, q = menu["reward"], row["route"], row["q"]
        paid = len(row["probes"])
        if not isclose(row["fee"],paid*menu["probe_fee"],abs_tol=1e-10):
            raise ValueError("Mismatched diagnostic fee in scored ledger")
        expected = q[route] - (row["fee"]+row["route_fee"])/reward
        if not isclose(expected,row["expected_fraction"],abs_tol=1e-10):
            raise ValueError("Mismatched expected reward in scored ledger")
        realized = row["net"]/reward
        oracle = max(q[o["badge"]]-o["fee"]/reward for o in menu["options"])
        win = int(row["success"])
        c = self.c
        c.update(jobs=1, successes=win, failures=1-win, probes=paid, paid_jobs=int(paid>0),
                 two_test_jobs=int(paid==2), probe_fees=row["fee"], route_fees=row["route_fee"],
                 gross_reward=win*reward, net_total=row["net"], normalized_total=realized,
                 expected_total=expected, optimal_total=oracle, decision_ns=row["decision_ns"],
                 learn_ns=row["learn_ns"], horizon_sum=row["horizon"])
        if paid==2:
            c["second_after_pass" if row["outcomes"][0] else "second_after_fail"] += 1
        for name, include in (("early",row["job"]<32), ("late",row["job"]>=length-32)):
            if include:
                c[name+"_jobs"] += 1
                c[name+"_expected_sum"] += expected
                c[name+"_horizon_sum"] += row["horizon"]
        self.decision_times.append(row["decision_ns"])
        self.learning_times.append(row["learn_ns"])
        self.learned_bytes = max(self.learned_bytes,row["learned_bytes"])

    def absorb(self, other):
        self.c.update(other.c)
        self.decision_times.extend(other.decision_times)
        self.learning_times.extend(other.learning_times)
        self.learned_bytes = max(self.learned_bytes,other.learned_bytes)

    def result(self):
        c, n = self.c, self.c["jobs"]
        keep = ("jobs", "successes", "failures", "probes", "paid_jobs", "two_test_jobs",
                "second_after_pass", "second_after_fail", "probe_fees", "route_fees", "net_total",
                "gross_reward", "decision_ns", "learn_ns", "expected_total")
        d, u = sorted(self.decision_times), sorted(self.learning_times)
        return {name:c[name] for name in keep} | dict(
            success_rate=c["successes"]/n, net_mean=c["net_total"]/n,
            expected_fraction=c["expected_total"]/n, realized_fraction=c["normalized_total"]/n,
            mean_regret=(c["optimal_total"]-c["expected_total"])/n, mean_horizon=c["horizon_sum"]/n,
            early_fraction=c["early_expected_sum"]/c["early_jobs"], late_fraction=c["late_expected_sum"]/c["late_jobs"],
            early_horizon=c["early_horizon_sum"]/c["early_jobs"], late_horizon=c["late_horizon_sum"]/c["late_jobs"],
            decision_p50_ms=quantile(d,.50)/1e6, decision_p95_ms=quantile(d,.95)/1e6,
            learning_p50_ms=quantile(u,.50)/1e6, learning_p95_ms=quantile(u,.95)/1e6,
            learned_bytes=self.learned_bytes)


def _resource_totals(rows):
    peaks = ("peak_learned_bytes","parked_peak_bytes","process_peak_bytes")
    sums = ("cpu_s","wall_s","checkpoint_bytes","decision_ns","learn_ns")
    answer = {key:max(r[key] for r in rows) for key in peaks}
    answer.update({key:sum(r[key] for r in rows) for key in sums})
    # Include instrumentation fields recorded by the worker in newer evidence.
    for name in rows[0]:
        if ("workspace" in name or "replay" in name) and ("bytes" in name or "peak" in name):
            answer[name] = max(r[name] for r in rows)
    return answer


def analyze(out):
    out = Path(out)
    manifest = read(out/"manifest.json")
    p, seeds = manifest["protocol"], manifest["seeds"]
    methods, domains, conditions = p["methods"], p["domains"], p["conditions"]
    group_buckets, world_rows = defaultdict(Bucket), {}
    strategies, meters = defaultdict(Counter), defaultdict(list)
    recoveries = []
    for seed in seeds:
        for method in methods:
            tag = f"{seed}-{method}"
            batches = defaultdict(list)
            with gzip.open(out/"ledgers"/f"{tag}.jsonl.gz", "rt", encoding="utf-8") as stream:
                for line in stream:
                    row = json.loads(line)
                    if row["method"] != method or row["seed"] != seed:
                        raise ValueError(f"Wrong worker identity in {tag}")
                    batches[row["domain"],row["condition"]].append(row)
            required = {("parcel","source"), *(("parcel",c) for c in RETENTION),
                        *((d,c) for d in domains for c in conditions)}
            if set(batches) != required:
                raise ValueError(f"Missing or extra scored branch in {tag}: {set(batches)^required}")
            for (domain,cond), rows in batches.items():
                n = p["source_jobs"] if cond=="source" else p["retention_jobs"] if cond in RETENTION else p["jobs"]
                if [r["job"] for r in rows] != list(range(n)):
                    raise ValueError(f"Incomplete or shuffled ledger in {tag} {domain}/{cond}")
                if cond == "switching":
                    recoveries.extend(recovery(rows))
                bucket = Bucket()
                for row in rows:
                    bucket.add(row,n)
                    stat = strategies[method,domain,cond,row["strategy"]]
                    stat.update(count=1, early=int(row["job"]<32), late=int(row["job"]>=n-32),
                                blocks=int(row["job"]%p["block"]==0), updated=int(row["learning"]["updated"]),
                                return_sum=row["net"]/row["public"]["reward"], probes=len(row["probes"]),
                                double=int(len(row["probes"])==2), horizon_sum=row["horizon"])
                bucket_result = bucket.result()
                world_rows[seed,method,domain,cond] = bucket_result
                group_buckets[method,domain,cond].absorb(bucket)
            meters[method].append(read(out/"resources"/f"{tag}.json"))

    def mean_world(s,m,d,field):
        return fmean(world_rows[s,m,d,c][field] for c in conditions)

    def paired(rows):
        return comparison(rows,p["bootstrap_draws"],p["bootstrap_seed"])

    tests, comparisons, adverse, retention = {}, [], [], []
    for d in domains:
        for label, rivals in ([(m,[m]) for m in (*CONTROLS,*ABLATIONS)] + [("strongest",CONTROLS)]):
            stats = paired([[mean_world(s,m,d,"expected_fraction") for m in ("baby",*rivals)] for s in seeds])
            comparisons.append(dict(domain=d,control=label,**stats))
            if label=="strongest":
                tests[d+" material net advantage"] = stats["interval95"][0] >= .01
            elif label=="untrained":
                tests[d+" learned policy advantage"] = stats["interval95"][0] > 0
        strongest = max(CONTROLS, key=lambda m:fmean(mean_world(s,m,d,"expected_fraction") for s in seeds))
        success_diff = fmean(mean_world(s,"baby",d,"success_rate")-mean_world(s,strongest,d,"success_rate") for s in seeds)
        tests[d+" realized success noninferiority"] = success_diff >= -.02-1e-12
        comparisons[-1].update(strongest_point_control=strongest, success_difference=success_diff)
        for c in conditions:
            local = {m:fmean(world_rows[s,m,d,c]["expected_fraction"] for s in seeds) for m in ("baby",*CONTROLS)}
            control = max(CONTROLS,key=local.get)
            adverse.append(dict(domain=d,condition=c,control=control,effect=local["baby"]-local[control],
                                stage2_adaptive_effect=local["baby"]-local["stage2_adaptive"]))
        observed = paired([[world_rows[s,"baby","parcel","retention_"+d]["expected_fraction"],
                            world_rows[s,"baby","parcel","retention_before"]["expected_fraction"]] for s in seeds])
        retention.append(dict(after_domain=d, **observed))
        tests[d+" familiar-task retention"] = observed["interval95"][0] >= -.03
    transfer = paired([[mean_world(s,m,"stream","early_fraction") for m in ("baby","transfer_reset")] for s in seeds])
    tests["early strategy transfer"] = transfer["interval95"][0] > 0

    full_cost = {}
    for m in methods:
        groups = [v for (s,method,d,c),v in world_rows.items() if method==m and c not in RETENTION]
        total = sum(g["expected_total"] for g in groups)
        count = sum(g["jobs"] for g in groups)
        full_cost[m] = dict(jobs=count, normalized_expected_total=total, expected_fraction=total/count,
                            net_total=sum(g["net_total"] for g in groups),
                            source_expected_total=sum(world_rows[s,m,"parcel","source"]["expected_total"] for s in seeds))
    tests["source plus deployment return"] = full_cost["baby"]["normalized_expected_total"] >= max(
        full_cost[m]["normalized_expected_total"] for m in CONTROLS)-1e-10
    resources = {m:_resource_totals(rows) for m,rows in meters.items()}
    tests["budget ceilings"] = all(r["peak_learned_bytes"] <= p["memory"]
                                   and r["parked_peak_bytes"] <= p["memory"]
                                   and r["process_peak_bytes"] <= p["process_bytes"] for r in resources.values())
    recovery_groups = []
    for m in methods:
        for d in domains:
            events = [v for v in recoveries if (v["method"],v["domain"])==(m,d)]
            eligible = [v for v in events if v["evaluable"]]
            solved = [v for v in eligible if v["lag"] is not None]
            recovery_groups.append(dict(method=m,domain=d,onsets=len(events),evaluable=len(eligible),
                 insufficient_menus=len(events)-len(eligible), recovered=len(solved),
                 censored=len(eligible)-len(solved), restricted_mean=fmean(v["restricted_lag"] for v in eligible)
                 if eligible else None, recovered_mean=fmean(v["lag"] for v in solved) if solved else None))
    passed = all(tests.values())
    summary = dict(protocol=p["id"], seeds=seeds,
        groups=[dict(method=m,domain=d,condition=c,**v.result()) for (m,d,c),v in sorted(group_buckets.items())],
        per_world=[dict(seed=s,method=m,domain=d,condition=c,**v) for (s,m,d,c),v in sorted(world_rows.items())],
        learning=[dict(method=m,domain=d,condition=c,strategy=routine,count=v["count"],early=v["early"],
                    late=v["late"],blocks=v["blocks"],updates=v["updated"],probes=v["probes"],
                    two_test_jobs=v["double"],mean_horizon=v["horizon_sum"]/v["count"],
                    mean_realized=v["return_sum"]/v["count"])
                    for (m,d,c,routine),v in sorted(strategies.items())],
        comparisons=comparisons,transfer=transfer,retention=retention,recoveries=recoveries,
        recovery_groups=recovery_groups,adverse=adverse,resources=resources,full_cost=full_cost,
        decision=dict(advance=passed,performance_gate=passed,tests=tests,
                      status="conditional on independent verification"),
        interval_method="Percentile bootstrap with linear interpolation, paired by world. In the strongest-control contrast the comparator is reselected inside each resample.")
    dest = out/"summary.json"
    temporary = dest.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False),encoding="utf-8")
    temporary.replace(dest)
    return summary
