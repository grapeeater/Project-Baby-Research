# Brief for each world author (proposed; given verbatim, only the file name differs)

Not used yet: no author is started until the owner approves `PROPOSAL.md`.

You are writing one small hidden-rule "world" for a learning experiment. The experiment is only
valid if nobody else sees your rules before it runs.

Working directory: `C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby`

1. Read **only** `stage11/env.py`. It defines the interface, to which this experiment adds one rule,
   `locks`, described below. Do not open, search or list any other file or folder in the
   repository, including other worlds and the source of the check below. Do not look at git history.
   Do not list running processes.
2. Write the one file named at the end of this brief, with your file-writing tool. Never pass the
   world's code on a command line. It defines `class Family` with `__init__(self, seed)`,
   `right(self, changed, step, attrs)`, `requires(self, target, other)` and
   `locks(self, finished, other)`. Import nothing from the project. Rules must be pure and
   deterministic for a given seed (use `random.Random(f"<yourfile>/{seed}")` if you draw
   parameters).
3. `locks(finished, other)` is true when completing the target `finished` permanently locks the
   target `other`, so that `other` can never advance if it is not already complete.
4. Shape of `requires` (is `other` needed before `target`?) and of `locks`: each is true exactly
   when at most **two** conditions both hold. Each condition looks at one quantity made by adding
   and/or subtracting some of the six visible values (the three of the first argument and the three
   of the second, each counted +1, -1 or not at all) and says that the quantity equals a number,
   has a given remainder when divided by 4, lies in a range, or belongs to a set of numbers.
   `requires` must never form a cycle; `locks` may.
5. Locks must matter and must be survivable. Two things have to be common: tasks where finishing
   one target too early spoils what another order would have completed, and long chains of
   prerequisites that can still be completed in some order. So a lock rule should rarely hold
   between two targets where one is needed for the other, should not run against the prerequisite
   order, and should cover a modest share of ordered pairs (roughly one in twenty to one in ten).
   A lock rule that only repeats the prerequisite order never matters.
6. Shape of `right` (correct choice 0-3), for each dial step and for **both** laws: either
   (a lookup on at most two of the three values) plus whole-number multiples of the three values,
   mod 4; or whole-number multiples of the three values, plus a constant, plus an extra amount
   added only when one condition holds (one position has a given value, or two positions are
   equal), mod 4.
7. `changed=True` is a second law of the same world: it differs from the first on 10-50% of
   choices.
8. Write ordinary rules that a person might plausibly come up with. There is no need to be unusual
   or clever.
9. Check your file with `py -3.12 -m stage18b.eligibility check <name>` (it can take a few
   minutes). It should report `'eligible': True`. If not, change your own file according to what
   failed and check again: `interface` (the `env.py` requirements), `prerequisite`, `choices` and
   `locks` (a rule is not of the stated shape), `long_chains` (too few long tasks can be completed:
   locks fight the prerequisite order), `traps` (too few tasks where a wrong order matters), `new`
   (a prerequisite or lock rule repeats one already in use). Do not write any other file.
10. **Your final reply must not describe your rules, their form, or any number about them.** Reply
    only with the file name and whether it was reported eligible.

File to write: `stage18b/sealed/<name>.py`
