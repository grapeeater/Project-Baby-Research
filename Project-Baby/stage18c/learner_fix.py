"""Stage XVIII-c development: the routing candidate, with aliased adopted worlds kept apart.

Why this exists
---------------
Devin's routing candidate (`learner_route.OpenTurnNoCleanHome`) lifted Stage XVI's old-law-return
row from the branching learner's 0.764 to about 0.91, but its full comparison failed P10 (`twin`):
seven of 54 twin lifetimes established false facts, up to 32 in one, and A fell to 47% after the
first twin visit.

The cause, established by tracing the failing lifetime (`q9+q10+q11+q12`, seed 99003):

- The twin shares A's *choice* law but has B's *prerequisites* and *locks*.  A choice-based
  dispute (`disputed()` in `stage18c/learner.py`) therefore never fires, and the twin is not
  branched: it is *adopted* by a search, as a new world.
- `ADOPT_KIN` then records the adopted twin as kin to A, so the routing corrections (fast kin
  switching and the "follow" step) move the settled memory back to A during the twin, because A's
  choice law fits the twin's choices.
- The twin's prerequisite and lock facts (B's) are then learned into A's memory as "new" facts,
  and the ordinary establishment step promotes 32 of them, false for A.

Turning `ADOPT_KIN` off fixes the twin but costs the changed-rule return test, because a *different
world with different choices* (the B visited between two stays of a changed law) is also adopted,
and switching back to the changed law on return relies on that link.

The fix distinguishes the two by the one thing that separates them: their choice law.  An adopted
memory whose choices *disagree* with the world it left is a different or changed choice law, and is
recorded as kin so the routing can switch to it on return.  An adopted memory whose choices
*agree* with the world it left - the twin - is an aliased world that differs only in prerequisites
and locks; recording it as kin would let the routing move the settled memory back into the
contradicted world, which is exactly the failure above.  It is therefore not linked.

Nothing else differs from `OpenTurnNoCleanHome`: the constants, the follow step, the retention of
agreeing unverified tasks and the establishment bar are all unchanged.
"""
from stage18c.learner_route import OpenTurnNoCleanHome


class Fixed(OpenTurnNoCleanHome):
    """The routing candidate, with adopted worlds kept as kin only when their choices differ.

    A branched memory is still kin to its parent (so Stage XVI's old-law-return row keeps its
    routing benefit), and an adopted memory with a different choice law is linked too (so the
    changed-rule return test keeps its switching).  An adopted aliased world - one whose choices
    agree with the world it was left from - is not linked, which keeps its prerequisite and lock
    facts out of that world's memory.
    """

    ADOPT_KIN = False          # turn off Routed's unconditional lineage link

    def _adopt(self, scratch):
        left = self.searching["left"][0] if self.searching else None
        left_id = self.ids[left] if left is not None else None
        tasks = list(self.searching["tasks"]) if self.searching else []
        # A different choice law shows up as a "mismatch" (a verified choice of the world left
        # contradicted by an advanced choice).  An aliased world - the twin - shares the left
        # world's choices, so none of the search tasks is a mismatch against it.
        different_choices = left is not None and any(
            self._classify(left, task) == "mismatch" for task in tasks)
        super()._adopt(scratch)          # Routed._adopt, with ADOPT_KIN=False: links nothing
        if left_id is not None and left_id in self.ids and different_choices:
            self.kin.add(frozenset((left_id, self.ids[self.home])))
