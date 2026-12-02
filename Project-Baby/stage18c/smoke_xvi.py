"""Small controlled Stage XVI comparisons on used development worlds."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from stage18c.dev_route import run_xvi


def returns(row):
    hits = []
    for start in [120, 130, 140, 150, 160, 170]:
        hit = [ok for affected, ok, _ in row['episodes'][start:start + 10] if affected]
        if hit:
            hits.append(int(hit[0]))
    return hits


def one(task):
    return run_xvi(task)


def summary(row):
    hits = returns(row) if row['condition'] == 'alternate' else []
    return dict(family=row['family'], condition=row['condition'], seed=row['seed'], arm=row['arm'], hits=hits,
                return_rate=sum(hits) / len(hits) if hits else None,
                success=sum(ok for _, ok, _ in row['episodes']), memories=row['memories'],
                first30=sum(ok for _, ok, _ in row['episodes'][:30]) / 30,
                events=row['events'])


def main():
    families = sys.argv[1].split(',')
    arms = sys.argv[2].split(',')
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    seeds = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else [72001]
    conditions = sys.argv[5].split(',') if len(sys.argv) > 5 else ['change', 'alternate']
    work = [(family, condition, seed, arm)
            for family in families for condition in conditions for seed in seeds for arm in arms]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(one, work))
    out = Path("stage18c/dev") / ("focus-xvi-" + "-".join(families) + "-" + "-".join(arms) + "-" + "-".join(map(str, seeds)) + ".jsonl")
    with out.open("a") as handle:
        for row in rows:
            handle.write(json.dumps(row) + chr(10))
    for row in rows:
        print(summary(row))
    print("wrote", out)


if __name__ == '__main__':
    main()
