"""Small changed-rule retention comparison on used development worlds."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from stage18c.dev_route import run_back


def one(task):
    return run_back(task)


def main():
    first, other = sys.argv[1], sys.argv[2]
    arms = sys.argv[3].split(',')
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 72001
    workers = min(int(sys.argv[5]) if len(sys.argv) > 5 else 3, 3)
    work = [(first, other, seed, arm) for arm in arms]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(one, work))
    out = Path('stage18c/dev') / f'focus-back-{first}-{other}-{seed}-{"-".join(arms)}.jsonl'
    with out.open('a') as handle:
        for row in rows:
            handle.write(json.dumps(row) + chr(10))
    for row in rows:
        first5 = [ok for affected, ok in row['visits'][3] if affected][:5]
        affected = [ok for affected, ok in row['visits'][3] if affected]
        print(dict(arm=row['arm'], first5=first5, first5_rate=sum(first5) / len(first5) if first5 else None,
                   affected_rate=sum(affected) / len(affected) if affected else None,
                   all30=sum(ok for _, ok in row['visits'][3]) / 30,
                   memories=row['memories'], events=row['events']))
    print('wrote', out)


if __name__ == '__main__':
    main()
