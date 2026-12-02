from concurrent.futures import ProcessPoolExecutor
from stage18c.dev_route import run_xvi


def main():
    work = [('alpha', 'alternate', 72001, a)
            for a in ['branch', 'fast', 'followret', 'followretfast', 'combinedretfast']]
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(run_xvi, work))
    for r in rows:
        hits = []
        for start in [120, 130, 140, 150, 160, 170]:
            hit = [ok for affected, ok, _ in r['episodes'][start:start + 10] if affected]
            if hit:
                hits.append(int(hit[0]))
        print(r['arm'], hits, sum(hits) / len(hits), 'succ', sum(ok for _, ok, _ in r['episodes']),
              'mem', r['memories'], r['events'])


if __name__ == '__main__':
    main()
