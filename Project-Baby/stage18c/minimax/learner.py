"""Stage XVIII-c learner: established knowledge cannot be contaminated by an unresolved context.

What went wrong in Stage XVIII-b
--------------------------------

A memory in Stage XVIII is meant to describe one world.  Its working view may hold several
choice laws (a hypothesis about the world, a rival law), but its established part may only hold
knowledge of the world the memory is about.

Stage XVIII-b let a second choice law into the established part of a mature memory without
evidence about *which world* that law belonged to.  In the lifetime that failed its P6 row,
world D (A's prerequisites and locks with another world's choices) looked like A with a changed
rule, the learner kept A's memory, and four rules of D's law were established inside it.  One of
them was true in D and false in A:

    ('c', 1, 0, 0, 3, 0, 2)

`stage18c/trace_p6.py` shows the whole path on that world set.

Stage XVIII-b's establishment rule let that happen for two reasons:

* a task is called "clean" when the choices it shows are held by the union of the established
  rules and the working view's rules, so a working hypothesis could certify itself;
* the guard against two worlds (`two_worlds`) needs sixteen comparable choices before it can
  call two laws two worlds.  With four rules it could not judge, and the mixed candidate became
  established knowledge.

The fix
--------

Established knowledge is extended only while the memory's world is identified.  Two facts about
a memory decide that:

* a task whose choices contradict the memory's established choices is not established; and
* while the working view holds a choice law that contradicts the memory's established choices,
  nothing new is established in that memory.

In both cases the world is not identified: either the law changed in this world, or she is
somewhere else.  Those two are not the same thing, and the difference cannot be told from the
choice laws alone, so the learner does not pretend to know.  The facts stay hypotheses in the
working view.  She keeps acting on them, they are still counted and reported as assumptions with
their consequences, and they are never called knowledge.  The memory's established part is left
exactly as it was: one world, one established law.

The rule applies to mature memories, where established knowledge exists to protect.  A young
memory bootstraps exactly as Stage XVIII-b's did, so first learning is unchanged.

Everything else is Stage XVIII-b: the choices she makes, the memories she makes, the knowledge
she lends to a new world, and the way she plans.  The Stage XVIII-b implementation, its record
and its results are untouched.
"""
from stage18.learner import two_worlds
from stage18b.learner import (MATURE, RECENT, STREAK, SURPRISES, UNFIT, YOUNG_STREAK,
                               Verified)


class Contextual(Verified):
    """Stage XVIII-b's verified memory, with identity-gated establishment."""

    def __init__(self, arm="baby"):
        super().__init__(arm)
        self.promoted = 0        # tasks that became established knowledge
        self.refused = 0         # tasks left unverified because the world was not identified

    # ---------------------------------------------------------------- identity
    @staticmethod
    def _single(mask):
        return bool(mask) and not mask & (mask - 1)

    def _contradicts_core(self, core, task):
        """Does this task show a choice that an established choice rules out?

        Only a single established choice counts: a mask with several bits left in it says that
        the learner does not know which choice is right yet, and is not contradicted by it.
        """
        for key, choice in self._shown_by(task):
            for context in core["contexts"]:
                mask = context.own.get(key)
                if self._single(mask) and not mask >> choice & 1:
                    return True
        return False

    def _view_contradicts_core(self, core, view):
        """Does the working view hold a law that contradicts the established one?

        This is the situation the failed lifetime reached: D's law sat in A's working view as a
        second context while A's established choices were still there beside it.  Until she can
        tell which world she is in, no task may become part of that memory's established
        knowledge.
        """
        for established in core["contexts"]:
            for other in view["contexts"]:
                for key, mask in established.own.items():
                    if not self._single(mask):
                        continue
                    theirs = other.own.get(key)
                    if self._single(theirs) and mask != theirs:
                        return True
        return False

    def _may_establish(self, core, view, task, candidate):
        """May this task become part of this memory's established knowledge?"""
        if self._verified(core) < MATURE:
            return True             # a young memory still bootstraps as before
        if len(candidate["contexts"]) > len(core["contexts"]):
            return False            # a second law would enter established knowledge
        if self._contradicts_core(core, task):
            return False            # it contradicts what is already established
        if self._view_contradicts_core(core, view):
            return False            # a rival law is present: the world is not identified
        return True

    # ---------------------------------------------------------------- establishing
    def _establish(self, index):
        """Move into the established part every task that enough clean tasks have followed.

        Stage XVIII-b's rule, with one addition: a task is promoted only while the memory's
        world is identified.  A refused task stays in the working view, where it is still acted
        on and still reported as a hypothesis.
        """
        pending = self.pend[index]
        clean, upto = 0, None
        needed = STREAK if self._verified(self.core[index]) >= MATURE else YOUNG_STREAK
        for position in range(len(pending) - 1, -1, -1):
            kind = pending[position][1]
            if kind == "clean":
                clean += 1
                if clean >= needed:
                    upto = position          # only what the whole run followed
                    break
            elif kind != "silent":
                break
        if not upto:
            return
        core = self.core[index]
        if (self._verified(core) >= MATURE
                and sum(kind == "surprising" for _, kind in pending[-RECENT:]) >= SURPRISES):
            return
        later = {}          # choices seen by established knowledge and by the later clean tasks
        for context in core["contexts"]:
            for key, mask in context.own.items():
                if not mask & (mask - 1):
                    later.setdefault(key, set()).add(mask.bit_length() - 1)
        for task, kind in pending[upto:]:
            if kind == "clean":
                for key, choice in self._shown_by(task):
                    later.setdefault(key, set()).add(choice)
        accepted = []
        contradicts = {}
        for position in range(upto - 1, -1, -1):
            task, kind = pending[position]
            if not self._rivals_ruled_out(index, position, contradicts):
                continue
            if kind in UNFIT:
                continue
            seen = self._shown_by(task)
            known = [choice in later[key] for key, choice in seen if key in later]
            if all(known) and (kind != "silent" or known):
                accepted.append(task)
                if kind == "clean":
                    for key, choice in seen:
                        later.setdefault(key, set()).add(choice)

        for task in reversed(accepted):
            candidate = self._learn_into(core, task)
            if not self._may_establish(core, self.worlds[index], task, candidate):
                self.refused += 1
                continue                # stay unverified: the world is not identified yet
            if not two_worlds(candidate):
                core = candidate
                self.promoted += 1
        self.core[index] = core
        del pending[:upto]
