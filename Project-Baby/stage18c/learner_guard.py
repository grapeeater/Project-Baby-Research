"""Stage XVIII-c development: the routing candidate with a lock/prerequisite-aware establishment gate.

Diagnosis (see DEVELOPMENT notes): the twin world shares A's *choice* law but has B's
*prerequisites* and *locks*.  `disputed()` in `stage18c/learner.py` only compares settled *choice*
rules, so while Baby is in the twin the establishment gate sees no dispute.  Devin's routing
(`follow`, fast kin switching) moves the settled memory back to A during the twin because A's
choice law fits the twin's choices, and the twin's prerequisite/lock facts are then established in
A's memory as though they were A's.

The fix here does not change routing or the constants.  It widens the one gate that decides
whether a mature memory may establish anything new: a memory is "open" (nothing may be
established) while its working view also contradicts the memory's *established prerequisites or
locks*, not only its established choices.  A prerequisite or lock contradiction is exactly what
tells the twin apart from A, so the same protection that keeps a changed *choice* law out of a
mature memory now keeps a different world's prerequisite/lock law out too.

Nothing is erased: the established prerequisite/lock knowledge is untouched; it is only not added
to while it is contradicted.
"""
from stage18.learner import MATURE
from stage18c.learner import disputed, settled
from stage18c.learner_route import OpenTurnNoCleanHome


def relation_disputed(core, view):
    """Does `view` hold a lock or prerequisite fact that contradicts an established one?"""
    for kind in ("relations", "locking"):
        c, v = core[kind], view[kind]
        if (v.yes & c.no) or (v.no & c.yes):
            return True
        # a "some" group the established knowledge rules out is also a dispute
        if any(not group & c.no and all(p in c.no for p in group) for group in v.some):
            return True
    return False


def disputed_any(core, view):
    """A choice dispute (as before) or a prerequisite/lock dispute."""
    return disputed(core, view) or relation_disputed(core, view)


class Guarded(OpenTurnNoCleanHome):
    """The routing candidate, but a mature memory establishes nothing while its prerequisites or
    locks are contradicted by what it has seen, exactly as it establishes nothing while its
    choices are."""

    def _establish(self, index):
        core = self.core[index]
        if self._verified(core) >= MATURE:
            if disputed(core, self.worlds[index]):
                if self._bar(index):
                    self.branch_from = index
                return
            if relation_disputed(core, self.worlds[index]):
                # keep the choice-law branching path untouched; a prerequisite/lock dispute only
                # blocks establishment, it does not branch (the branch machinery is choice-based)
                return
        super()._establish(index)


# The branch-lineage fast-switching variant, same guard.  Exposed so each control can be rerun.
class GuardedFast(Guarded):
    pass
