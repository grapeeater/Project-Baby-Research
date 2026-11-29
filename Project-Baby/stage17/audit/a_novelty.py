"""How new are the Stage XVIb (k) and XVII (m) worlds? Each world's prerequisite relation (and lock
relation) as a set of ordered pairs, compared by shared/either with every earlier family over many
seeds, with the audit's own code. Also the expressibility of each by the audit's own enumeration.

py -3.12 stage17/audit/a_novelty.py
"""
import importlib
import sys
from itertools import product
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
TUP = list(product(range(4), repeat=3))
V = np.array([[*TUP[i // 64], *TUP[i % 64]] for i in range(4096)]).T
OFF = np.array([i // 64 != i % 64 for i in range(4096)])
C = np.array([c for c in product((-1, 0, 1), repeat=6) if any(c)])
HALF = np.array([c for c in C if c[np.flatnonzero(c)[0]] > 0])
TERMS = HALF @ V


def table(fn):
    return np.array([t != u and bool(fn(t, u)) for t in TUP for u in TUP])


def two_value_sets(truth):
    """Expressible as at most two (signed sum in a value set) conditions? Own enumeration."""
    yes, no = np.flatnonzero(truth), np.flatnonzero(~truth & OFF)
    if not len(yes):
        return False
    acc = np.zeros((len(TERMS), 37), bool)
    acc[np.arange(len(TERMS))[:, None], TERMS[:, yes] + 18] = True
    hold = np.take_along_axis(acc, TERMS[:, no] + 18, axis=1).astype(np.float32)
    return bool((hold.sum(1) == 0).any()) or bool(((hold @ hold.T) == 0).any())


def overlap(a, pool):
    both = (pool & a).sum(1)
    either = (pool | a).sum(1)
    return float((both / np.maximum(either, 1)).max()) if len(pool) else 0.0


def load(pack, name, seed):
    return importlib.import_module(f"{pack}.sealed.{name}").Family(seed)


def older():
    from stage12 import study as xii
    from stage13.study import family as f13
    from stage14.study import family as f14
    out = {}
    for name in ("alpha", "beta", "toddler", "s1", "s2", "s3", "oldsealed"):
        out[name] = [table(xii.family(name, s).requires) for s in range(1, 200)]
    for i in range(1, 9):
        out[f"f{i}"] = [table(f13(f"f{i}", s).requires) for s in range(1, 200)]
        out[f"g{i}"] = [table(f14(f"g{i}", s).requires) for s in range(1, 200)]
        out[f"h{i}"] = [table(load("stage16", f"h{i}", s).requires) for s in range(95001, 95025)]
    return {k: np.unique(np.array(v), axis=0) for k, v in out.items()}


def main():
    pool = older()
    everything = np.concatenate(list(pool.values()))
    print("earlier prerequisite relations (distinct):", len(everything))
    ks = {f"k{i}": np.array([table(load("stage16b", f"k{i}", s).requires) for s in range(96001, 96025)]) for i in range(1, 9)}
    ms = {f"m{i}": np.array([table(load("stage17", f"m{i}", s).requires) for s in range(97001, 97025)]) for i in range(1, 9)}
    ml = {f"m{i}": np.array([table(load("stage17", f"m{i}", s).locks) for s in range(97001, 97025)]) for i in range(1, 9)}
    seen = everything
    for group in (ks, ms):
        for name, mine in group.items():
            closest = max(overlap(t, seen) for t in mine)
            which = max(pool, key=lambda k: max(overlap(t, pool[k]) for t in mine))
            sib = max((max(overlap(t, o) for t in mine), n) for n, o in group.items() if n != name)
            print(f"{name}: distinct relations in 24 seeds {len(np.unique(mine, axis=0))}; pairs true {mine.sum(1).min()}-{mine.sum(1).max()};"
                  f" two-condition form {all(two_value_sets(t) for t in np.unique(mine, axis=0))};"
                  f" closest earlier {closest:.2f} ({which} {max(overlap(t, pool[which]) for t in mine):.2f}); closest sibling {sib[1]} {sib[0]:.2f}")
        seen = np.concatenate([seen, *group.values()])
    print("lock relations:")
    for name, mine in ml.items():
        sib = max((max(overlap(t, o) for t in mine), n) for n, o in ml.items() if n != name)
        pre = max(overlap(t, seen) for t in mine)
        print(f"{name}: distinct {len(np.unique(mine, axis=0))}; pairs true {mine.sum(1).min()}-{mine.sum(1).max()};"
              f" two-condition form {all(two_value_sets(t) for t in np.unique(mine, axis=0))};"
              f" closest sibling lock {sib[1]} {sib[0]:.2f}; closest to any prerequisite relation {pre:.2f}")


if __name__ == "__main__":
    main()
