# Brief given to each world author (verbatim; only the two file names differ)

You are writing two small hidden-rule "worlds" for a learning experiment. The experiment is only
valid if nobody else sees your rules before it runs.

Working directory: `C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby`

1. Read **only** `stage11/env.py`. It defines the interface. Do not open, search or list any other
   file or folder in the repository, including other worlds. Do not look at git history.
2. Write the two files named at the end of this brief. Each defines `class Family` with
   `__init__(self, seed)`, `right(self, changed, step, attrs)` and `requires(self, target, other)`.
   Import nothing from the project. Rules must be pure and deterministic for a given seed
   (use `random.Random(f"<yourfile>/{seed}")` if you draw parameters).
3. `requires` says whether `other` must be finished before `target`. Make it a relation between
   the two targets' three visible values that a person could state in a sentence or two. It must
   not be an arbitrary lookup of individual pairs, and it must never form a cycle.
4. `right` gives the correct choice (0-3) for a dial step and a target's values. `changed=True`
   is a second law of the same world: it differs on 10-50% of choices, in a way a person could
   state in a sentence.
5. Your two worlds must differ in the form of their prerequisite relation. At least one of them
   must not order targets by the total of their three values. Try to think of relations you have
   not seen suggested here.
6. Check each with `env.check_family(Family, range(95001, 95025))`; it must return an empty list.
   Run it with `py -3.12`. Do not write any other file into the repository.
7. **Your final reply must not describe your rules, their form, or any number about them.** Reply
   only with the two file names and whether `check_family` returned empty lists.

Files to write:
