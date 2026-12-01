"""Stage XVIII-c development learner: a disputed law is kept in a memory of its own.

Why this exists
---------------
Stage XVIII-c (`learner.py`) stops the contamination Stage XVIII-b suffered: in a mature memory,
while the rules she acts on dispute an established choice, nothing new is established. The cost is
that a real rule change inside one world is thrown away when she leaves (`DEVELOPMENT.md` has the
measurement: the first five affected tasks back are solved 45% of the time, against 59% for
Stage XVIII-b, which keeps the changed law at the risk that it is another world's).

The question the owner left open: can the changed law be kept without the contamination coming
back? Both failures have the same shape. A mature memory holds a law; new tasks disagree with it.
Either that is the same world with a changed rule, or it is another world that shares this world's
prerequisites and locks. Nothing she can see tells the two apart (Stage XVIII-c's docstring shows
why no agreement share separates them: a changed law keeps about half, and so does the failure's
world D).

So she does not decide. The old memory keeps what was established and nothing else; the disputed
stretch - the tasks that disagree - is kept as a memory of its own, once the same run of agreeing
tasks Stage XVIII-b already demands has been seen. Nothing is established in the old memory, and the
new law is not thrown away either. If it is the same world changed, the new memory is that world as
it now is; if it is another world, the new memory is that world. Which it was is settled later, by
evidence, or never - and then she holds both without asserting either.

No constant is added. The trigger is Stage XVIII-c's; the bar is Stage XVIII-b's (`STREAK`,
`YOUNG_STREAK`, `SURPRISES`); the memory machinery is Stage XVIII's. Used worlds only.

What must be watched in development (and is measured in `dev_branch.py`):
- memory size (P7) and whether a memory is dropped for want of room ("forgot");
- that nothing is changed where no dispute arises (one unchanged world);
- that the copies of Stage XVI and of the switching schedules still hold;
- that the return test - a world, its changed law, another world, then the changed law again -
  improves, which is the whole point.
"""
from stage18.learner import MATURE, MAX_WORLDS
from stage18b.learner import (BAD, RECENT, STREAK, SURPRISES, UNFIT, YOUNG_STREAK, Verified,
                              fork)
from stage18c.learner import disputed, settled


class Branching(Verified):
    def __init__(self, arm="baby"):
        super().__init__(arm)
        self.branch_from = None

    def _bar(self, index):
        """Would Stage XVIII-b establish something now? Its own first test, unchanged."""
        pending = self.pend[index]
        clean = 0
        needed = STREAK if self._verified(self.core[index]) >= MATURE else YOUNG_STREAK
        for position in range(len(pending) - 1, -1, -1):
            kind = pending[position][1]
            if kind == "clean":
                clean += 1
                if clean >= needed:
                    return position > 0 and sum(k == "surprising"
                                                for _, k in pending[-RECENT:]) < SURPRISES
            elif kind != "silent":
                return False
        return False

    def _establish(self, index):
        core = self.core[index]
        if self._verified(core) >= MATURE and disputed(core, self.worlds[index]):
            if self._bar(index):
                self.branch_from = index
            return
        super()._establish(index)

    def _stay_or_leave(self, task):
        self.branch_from = None
        super()._stay_or_leave(task)
        if (self.branch_from is not None and self.searching is None
                and self.home == self.branch_from):
            self._branch(self.branch_from)
        self.branch_from = None

    def _branch(self, index):
        """The disputed stretch becomes a memory of its own; the old memory goes back to what was
        established. Nothing is decided about whether it was the same world changed."""
        known = {}
        for key, mask in settled(self.core[index]):
            known[key] = known.get(key, 0) | mask
        pending = self.pend[index]
        first = next((i for i, (task, _) in enumerate(pending)
                      if any(key in known and not known[key] >> choice & 1
                             for key, choice in self._shown_by(task))), None)
        if first is None:
            return
        tasks = [task for task, kind in pending[first:] if kind not in UNFIT]
        self.pend[index] = []
        self.worlds[index] = fork(self.core[index])      # the old memory: established knowledge only
        made = self._new_memory()
        self.worlds.append(made)
        self.core.append(fork(made))
        self.pend.append([])
        self.serial += 1
        self.ids.append(self.serial)
        self.home = len(self.worlds) - 1
        for task in tasks:
            if self._classify(self.home, task) not in BAD:
                self._add(self.home, task)
        if len(self.worlds) > MAX_WORLDS:
            self._drop(min(range(len(self.worlds) - 1), key=lambda i: self._verified(self.core[i])))
            self.events.append("forgot")
        self.confirmed = None
        self.history, self.doubt, self.rival, self.doubtful = [], 0.0, {}, []
        self.stash = None
        self.events.append("branch")
