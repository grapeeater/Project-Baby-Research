"""AUDITOR'S SKETCH, not a proposed learner and not evidence for any registered row.

Question from the implementer: can the cost of the Stage XVIII-c rule be avoided honestly?

The XVIII-c rule: in a mature memory, while the rules she acts on dispute an established choice,
nothing is established; the disputed law is thrown away when she leaves.

This sketch: the same condition and the same bar (the run of agreeing tasks Stage XVIII-b needs
before it establishes), but when the bar is met the disputed stretch is filed as a memory of its
own. The mature memory goes back to what was established. She never has to decide whether it is
"the same world with a changed rule" or "another world with the same prerequisites": either way the
old memory stays what it was and the new law is kept somewhere.

No constant is added. Used worlds only.
"""
from stage18.learner import MATURE, MAX_WORLDS
from stage18b.learner import BAD, RECENT, STREAK, SURPRISES, UNFIT, YOUNG_STREAK, Verified, fork
from stage18c.learner import disputed, settled


class Branching(Verified):
    def __init__(self, arm="baby"):
        super().__init__(arm)
        self.branch_from = None

    def _bar(self, index):
        """Would Stage XVIII-b establish something now? (its own first test, copied)"""
        pending = self.pend[index]
        clean = 0
        needed = STREAK if self._verified(self.core[index]) >= MATURE else YOUNG_STREAK
        for position in range(len(pending) - 1, -1, -1):
            kind = pending[position][1]
            if kind == "clean":
                clean += 1
                if clean >= needed:
                    return position > 0 and sum(k == "surprising" for _, k in pending[-RECENT:]) < SURPRISES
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
        if self.branch_from is not None and self.searching is None and self.home == self.branch_from:
            self._branch(self.branch_from)
        self.branch_from = None

    def _branch(self, index):
        known = {}
        for key, mask in settled(self.core[index]):
            known[key] = known.get(key, 0) | mask
        pending = self.pend[index]
        first = next((i for i, (task, _) in enumerate(pending)
                      if any(key in known and not known[key] >> choice & 1 for key, choice in self._shown_by(task))), None)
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
