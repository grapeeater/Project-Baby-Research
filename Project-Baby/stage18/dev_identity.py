"""Development only: inside one world, is she still exactly the Stage XVII learner?

py -3.12 -m stage18.dev_identity [tasks]

Same lock world, same 150 learning tasks. Compares every action, the stored facts at the end, and
the memories created (there should be one).
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product

from stage17.devlocks import locked
from stage17.learner import Planning
from stage18.learner import Persisting
from stage18.run import scene_for, train

NAMES = ("alpha", "beta", "s2", "g7", "k1", "k3", "k5", "f6")


def run(task):
    name, seed, count = task
    rules = locked(name, 72001 + (seed % 2))
    old, new = Planning("baby"), Persisting("baby")
    for index in range(count):
        scene = scene_for(rules, name, seed, "identity", index)
        a = train(old, rules, scene, set())["log"]
        b = train(new, rules, scene, set())["log"]
        if a != b:
            return name, seed, index, len(new.worlds)
    same = (old.relations.yes == new.relations.yes and old.relations.no == new.relations.no
            and old.locking.yes == new.locking.yes and old.locking.no == new.locking.no)
    return name, seed, None if same else "facts differ", len(new.worlds)


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    work = [(n, s, count) for n, s in product(NAMES, (77001, 77002, 77003))
            if locked(n, 72001 + (s % 2))]
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(run, work))
    differing = [r for r in rows if r[2] is not None]
    print("lifetimes", len(rows), "| any action or fact different:", len(differing), differing[:6],
          "| memories", sorted({r[3] for r in rows}))
