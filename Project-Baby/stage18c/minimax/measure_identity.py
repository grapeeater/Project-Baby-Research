"""How far apart are the choice laws that identity tests must separate?

Two questions, on used worlds only:

1. A different world: how often does world X's choice law agree with world A's on the same
   (step, attributes)?  Stage XVIII assumes about one time in four.
2. A changed rule inside one world: how often does the changed law agree with the old one?
   Stage XVI's worlds change between 10% and 50% of their choices.

The identity test that lets a second law into established knowledge has to separate these two.
This prints the agreement over every (step, attributes) key, which is the most the learner
could ever see.

py -3.12 -m stage18c.measure_identity
"""
import json
from pathlib import Path

from stage12.learner import TUPLES
from stage17.devlocks import locked
from stage18.run import Transfer

HERE = Path(__file__).resolve().parent


def laws(rules):
    return {(step, attrs): rules.right(False, step, attrs)
            for step in (0, 1) for attrs in TUPLES}


def agreement(one, other):
    a, b = laws(one), laws(other)
    same = sum(a[k] == b[k] for k in a)
    return same / len(a)


def changed_agreement(rules):
    same = total = 0
    for step in (0, 1):
        for attrs in TUPLES:
            total += 1
            same += rules.right(False, step, attrs) == rules.right(True, step, attrs)
    return same / total


def main():
    used = json.loads((HERE.parent / "stage18b" / "eligibility.json").read_text())
    sets = [list(s) for s in used["sets"]]
    from stage18b import study
    rows = []
    for names in sets:
        worlds = [study.eligibility.load(n) for n in names]
        for seed in (99001, 99003, 99006):
            made = [w(seed) for w in worlds]
            d = Transfer(made[0], made[3])
            rows.append(dict(set="+".join(names), seed=seed,
                             different=round(agreement(made[0], made[3]), 3),
                             transfer=round(agreement(made[0], d), 3)))
    print("A against X's choices (a different world):")
    for row in rows:
        print(" ", row)
    print("different-world agreement: max", max(r["different"] for r in rows),
          "min", min(r["different"] for r in rows),
          "mean", round(sum(r["different"] for r in rows) / len(rows), 3))
    print("transfer (A against A's prerequisites with X's choices): max",
          max(r["transfer"] for r in rows))

    changed = []
    for name in ("alpha", "beta", "s2", "g7", "k1", "k3", "k5", "f6"):
        for seed in (72001, 72002, 72003):
            from stage17.explore import family
            rules = family(name, seed)
            changed.append((name, seed, round(changed_agreement(rules), 3)))
    print("changed law inside one world:")
    for row in changed:
        print(" ", row)
    print("changed agreement: max", max(c[2] for c in changed),
          "min", min(c[2] for c in changed))


if __name__ == "__main__":
    main()
