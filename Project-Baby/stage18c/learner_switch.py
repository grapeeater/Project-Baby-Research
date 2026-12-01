"""Stage XVIII-c development learner: branching, and quicker to take up the memory that fits.

`learner_branch.py` (kept unchanged as a checkpoint) files a disputed stretch as a memory of its own
and goes back to the old one. It cannot tell "this world's law changed" from "another world", so it
keeps both. The cost, measured on Stage XVI: when one world's law flips every ten tasks she is slow
to act from the right one of the two (old law returns 0.764 against the 0.85 required).

What is changed here is only how fast she turns to a memory she already holds, and only between
memories that were filed from one another (`kin`): the old one and the stretch branched from it.

  - inside a task, the lead another memory needs is the one used outside learning (QUICK, floor
    -0.01) instead of TURN, once the memory in use is mature;
  - between tasks, the lead a kin memory needs before she goes to it is LEAD, not RIVAL.

Both are constants that already exist. Nothing here establishes anything: acting from a memory acts
from a copy, a task acted from another memory is still only ever "ambiguous" in the memory she is
settled in, and what Stage XVIII-b needs before a fact is established is untouched. Between two
memories that fit equally she does not choose: a lead is needed in either case.
"""
from stage18.learner import LEAD, MATURE, QUICK, RIVAL, TURN
from stage18c.learner_branch import Branching


class Switching(Branching):
    def __init__(self, arm="baby"):
        super().__init__(arm)
        self.kin = set()

    def _is_kin(self, one, other):
        return frozenset((self.ids[one], self.ids[other])) in self.kin

    def _branch(self, index):
        old = self.ids[index]
        super()._branch(index)
        if self.home is not None and self.ids[self.home] != old:
            self.kin.add(frozenset((old, self.ids[self.home])))

    def _reconsider(self):
        """Stage XVIII's rule, with the quick lead for a kin memory (see the module docstring)."""
        if len(self.worlds) == 1 or self._unsure():
            return super()._reconsider()
        here = self.acting
        if here is None or self._verified(self.worlds[here]) < MATURE:
            return super()._reconsider()
        options = [(self.fit[i], i) for i in range(len(self.worlds))
                   if i != here and not self.broken[i] and self._is_kin(here, i)]
        if options:
            value, other = max(options)
            if value > -0.01 and (self.broken[here] or value > self.fit[here] + QUICK):
                self._switch(other)
                return
        super()._reconsider()

    def _stay_or_leave(self, task):
        home = self.home
        for index in range(len(self.worlds)):
            if index != home and self._is_kin(home, index) and not self.broken[index]:
                gain = self.fit[index] - self.fit[home]
                if self.rival.get(index, 0.0) + gain >= LEAD:
                    # the lead is enough for kin: raise it to the bar the parent rule applies
                    self.rival[index] = RIVAL - gain
        super()._stay_or_leave(task)
