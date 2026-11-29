# Brief given to each world author (verbatim; only the two file names differ)

You are writing two small hidden-rule "worlds" for a learning experiment. The experiment is only
valid if nobody else sees your rules before it runs.

Working directory: `C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby`

1. Read **only** `stage11/env.py`. It defines the interface. Do not open, search or list any other
   file or folder in the repository, including other worlds and the source of the check below. Do
   not look at git history.
2. Write the two files named at the end of this brief. Each defines `class Family` with
   `__init__(self, seed)`, `right(self, changed, step, attrs)` and `requires(self, target, other)`.
   Import nothing from the project. Rules must be pure and deterministic for a given seed
   (use `random.Random(f"<yourfile>/{seed}")` if you draw parameters).
3. Shape of `requires` (is `other` needed before `target`?): true exactly when at most **two**
   conditions both hold. Each condition looks at one quantity made by adding and/or subtracting
   some of the six visible values (the three of `target` and the three of `other`, each counted
   +1, -1 or not at all) and says that the quantity equals a number, has a given remainder when
   divided by 4, lies in a range, or belongs to a set of numbers. It must never form a cycle.
4. Shape of `right` (correct choice 0-3), for each dial step and for **both** laws: either
   (a lookup on at most two of the three values) plus whole-number multiples of the three values,
   mod 4; or whole-number multiples of the three values, plus a constant, plus an extra amount
   added only when one condition holds (one position has a given value, or two positions are
   equal), mod 4.
5. `changed=True` is a second law of the same world: it differs from the first on 10-50% of
   choices.
6. Write ordinary rules that a person might plausibly come up with. There is no need to be unusual
   or clever. Your two worlds should differ from each other in their prerequisite rule.
7. Check your files with `py -3.12 -m stage16b.novelty check <name> <name>`. Each should report
   `'eligible': True`. If one does not, change your own file according to what failed
   (`new: False` means its prerequisite rule repeats one already in use) and check again.
   Do not write any other file into the repository.
8. **Your final reply must not describe your rules, their form, or any number about them.** Reply
   only with the two file names and whether each was reported eligible.

Files to write:
