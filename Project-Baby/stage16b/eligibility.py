"""Is a world's every rule one the learner can express? Decided from the rules alone.

py -3.12 -m stage16b.eligibility NAME [NAME...]     (worlds in stage16b/sealed)

Prerequisites: the learner's explanations (either tier) can express the true relation exactly, on
every final seed. Choices: for every seed, both laws and both dial steps, the correct choice is
exactly one of her compact forms: a table on at most two of the three values plus multiples of the
values (mod 4), or multiples plus a constant plus an amount added when one condition holds. A table
over all three values would fit anything and does not count. Nothing here runs the learner.
"""
import importlib
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product

import numpy as np

from stage11.env import check_family
from stage12.learner import (CONDITIONAL, KEYID, KEYS, SHIFT, TUPLES, Relations, library)
from stage13.learner import induce

SEEDS = range(96001, 96025)


def load(name):
    return importlib.import_module("stage16b.sealed." + name).Family


def required_pairs(rules):
    return np.array([t != u and bool(rules.requires(t, u)) for t in TUPLES for u in TUPLES])


def prerequisite_expressible(rules):
    truth = required_pairs(rules)
    yes = np.flatnonzero(truth)
    no = np.setdiff1d(np.flatnonzero(~truth), np.arange(64) * 65)
    literals = np.unpackbits(library()[0], axis=1).astype(bool)
    covering = literals[literals[:, yes].all(1)]
    wrong = covering[:, no]
    if (~wrong.any(1)).any():
        return True
    if len(wrong):
        matrix = wrong.astype(np.float32)
        if ((matrix @ matrix.T) == 0).any():
            return True
    relations = Relations()
    relations.yes, relations.no = set(yes.tolist()), set(no.tolist())
    return bool(relations.lookups()) or bool(len(induce(yes, no)[0]))


def compact_choice(right):
    """Is this map from the 64 targets to choices one of the compact forms?"""
    right = np.asarray(right)
    left = (right[None, :] - SHIFT) % 4                  # [offset, targets]
    for key, keys in zip(KEYS, KEYID):
        if len(key) > 2:
            continue
        fits = np.ones(len(SHIFT), bool)
        for cell in np.unique(keys):
            part = left[:, keys == cell]
            fits &= (part == part[:, :1]).all(1)
        if fits.any():
            return True
    return bool((CONDITIONAL == right[None, :]).all(1).any())


def choices_expressible(rules):
    return [(changed, step) for changed, step in product((False, True), (0, 1))
            if not compact_choice([rules.right(changed, step, t) for t in TUPLES])]


def check_seed(task):
    cls, seed = task
    rules = cls(seed)
    return prerequisite_expressible(rules), choices_expressible(rules)


def check(name):
    cls = load(name)
    problems = check_family(cls, SEEDS)
    results = [check_seed((cls, seed)) for seed in SEEDS]
    bad_choice = sorted({case for _, cases in results for case in cases})
    return dict(interface=problems[:5], prerequisite=all(p for p, _ in results),
                choices=not bad_choice, bad_choice_cases=bad_choice)


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=min(2, len(sys.argv) - 1)) as pool:
        for name, result in zip(sys.argv[1:], pool.map(check, sys.argv[1:])):
            print(name, result)
