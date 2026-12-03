"""The audit's failed-P6 lifetime for controlled routing learners."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import stage18c.dev_near as near_dev

c_tests = near_dev.c_tests
HERE = Path(__file__).resolve().parent


def one(arm):
    c_tests.make = near_dev.make
    return c_tests.run_failed(arm)


def main():
    arms = sys.argv[1].split(",") if len(sys.argv) > 1 else ["branch", "candidate"]
    workers = min(int(sys.argv[2]) if len(sys.argv) > 2 else len(arms), 3)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(one, arms))
    out = HERE / "dev" / f"route-failed-audit-{'-'.join(arms)}.json"
    out.write_text(json.dumps(rows, indent=1) + chr(10))
    for row in rows:
        print(json.dumps(row))
    print("wrote", out)


if __name__ == "__main__":
    main()
