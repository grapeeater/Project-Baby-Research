"""How much of a choice law does a real rule change keep, and how much do two different worlds
share? Counted over all 128 situations (2 steps x 64 targets), from the rules alone.

py -3.12 stage18c/audit/b_agree.py      writes out_b_agree.txt
"""
import importlib
from itertools import combinations

from b_common import HERE, SETS
from a18_common import TUP

KEYS = [(s, t) for s in (0, 1) for t in TUP]


def law(rules, changed=False):
    return [rules.right(changed, s, t) for s, t in KEYS]


def share(a, b):
    return sum(x == y for x, y in zip(a, b)) / len(a)


def spread(v):
    v = sorted(v)
    q = lambda p: v[min(len(v) - 1, int(p * len(v)))]
    return f"n {len(v)} min {v[0]:.2f} 10% {q(.1):.2f} median {q(.5):.2f} 90% {q(.9):.2f} max {v[-1]:.2f} | 0.40 to 0.60: {sum(.4 <= x < .6 for x in v)} | at or above 0.40: {sum(x >= .4 for x in v)}"


def main():
    out = []
    groups = {"stage16 h1-h8": [f"stage16.sealed.h{i}" for i in range(1, 9)], "stage16b k1-k8": [f"stage16b.sealed.k{i}" for i in range(1, 9)],
              "stage18 p5-p8": [f"stage18.sealed.p{i}" for i in range(5, 9)], "stage18b q (eligible)": [f"stage18b.sealed.q{i}" for i in (1, 3, 5, 7, 8, 9, 10, 11, 12)]}
    for name, mods in groups.items():
        seeds = range(99001, 99007) if "18b" in name else range(1, 13)
        kept, cross = [], []
        for seed in seeds:
            made = [importlib.import_module(m).Family(seed) for m in mods]
            kept += [share(law(r), law(r, True)) for r in made]
            cross += [share(law(a), law(b)) for a, b in combinations(made, 2)]
        out.append(f"{name}: a changed rule keeps: {spread(kept)}")
        out.append(f"{name}: two different worlds share: {spread(cross)}")
    out.append("")
    out.append("Stage XVIII-b formal run, A against D (D has X's choices), by set and seed:")
    for key in SETS:
        row = []
        for seed in range(99001, 99007):
            a = importlib.import_module("stage18b.sealed." + key[0]).Family(seed)
            x = importlib.import_module("stage18b.sealed." + key[3]).Family(seed)
            row.append(share(law(a), law(x)))
        out.append(f"  {key[0]}+{key[3]}: " + " ".join(f"{v:.2f}" for v in row))
    text = "\n".join(out)
    print(text)
    open(HERE / "out_b_agree.txt", "w").write(text + "\n")


main()
