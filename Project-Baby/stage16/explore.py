"""Feasibility on used worlds. py -3.12 -m stage16.explore [first seed]"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path

from stage15 import measure as xv
from stage16.measure import ARMS, CONDITIONS, checks, run, summarize

FAMILIES = ("alpha", "beta", "toddler", "s2", "g2", "g7", "f6")


def family(name, seed):
    return xv.family(name, seed)


if __name__ == "__main__":
    first = int(sys.argv[1]) if len(sys.argv) > 1 else 72001
    work = list(product(FAMILIES, CONDITIONS, range(first, first + 12), ARMS))
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(partial(run, rules_for=family), work, chunksize=1))
    out = Path(__file__).resolve().parent / "dev"
    stamp = 1
    while (out / f"used-{stamp}.json").exists():
        stamp += 1
    (out / f"used-{stamp}.json").write_text(json.dumps(rows))
    for arm in ARMS:
        mine = [r for r in rows if r["arm"] == arm]
        print(arm, json.dumps(summarize(mine)))
        for name in FAMILIES:
            s = summarize([r for r in mine if r["family"] == name])
            print("   ", name, {k: (round(v, 3) if isinstance(v, float) else v)
                                for k, v in s.items() if not k.endswith("_n") and k != "returns"})
    print(checks(summarize([r for r in rows if r["arm"] == "new"])))
