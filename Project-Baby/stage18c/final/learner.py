"""Final campaign corrections B, B′ and narrow A, as mixins over V4 Pro (`Fixed`) and EvidenceRouting.

Development on used worlds only. Nothing here is registered.

Outcome (stage18c/final/REPORT.md): `FixB2` (B′ over V4 Pro) is the final candidate. Strict B
(`FixB`) failed Stage XVI recovery, narrow A (`FixA`) added false facts on contamination schedules,
A with B′ (`FixAB2`) is identical to B′, and the EvidenceRouting variants kept losses. Those
classes stay here as the tested, rejected arms.

Correction B: a false alarm is filed like any other settlement
--------------------------------------------------------------
While she searches, the memory she just left keeps learning on the side, in case she is still
there (`Persisting._search_on`). When the search ends by returning to that memory (a "false
alarm"), Stage XVIII-b takes up that side copy and judges the search's tasks against it
(`Verified._settle`). The side copy has already learned those tasks, so every one of them agrees
with it: the experience certifies itself. That is step M1 of the diagnosed failure chain, and the
same flaw found in the cycle12 contamination.

Every other settlement already does it the honest way (`Verified._settle`, else-branch, and
`Verified._adopt`): the memory starts from what it held, and the search's tasks are offered one
at a time, judged before they are learned; a task that contradicts it (foreign or mismatch) is
left out. B removes the one exception. On a false alarm the memory goes back to its working view
from just before the search, its unverified list is the one it had then, and the tasks learned
during the search are offered to it in the ordinary way. Tasks that raised the doubt before the
search began were already filed while she was settled and are not offered twice.

No constant is added. Cost to watch: a real rule change judged a false alarm keeps only the
search tasks that agree with the old view; the rest must be learned again after she returns.

Correction A (narrow): what a false alarm admitted is not retained
------------------------------------------------------------------
When she leaves a kin memory, V4 Pro keeps its agreeing unverified tasks as "earlier" (retention,
`Routed._leave`), and a young memory does the same (`Verified._leave`). A narrows both: entries
admitted by a false-alarm settlement are not carried past the departure. Everything else about
retention is unchanged, so returning-rule recognition keeps what it was built on.
"""
from stage18b.learner import BAD, fork
from stage18c.learner_campaign import EvidenceRouting
from stage18c.learner_fix import Fixed


class Admitted(tuple):
    """A pending (task, kind) entry admitted by a false-alarm settlement (marked by narrow A)."""
    __slots__ = ()


def _returning(learner, index):
    search = learner.searching
    return bool(search) and search["left"][0] == index


def _false_alarm_happened(learner, index, mark):
    return (learner.searching is None and learner.home == index
            and "false alarm" in learner.events[mark:])


class PreSearch:
    """Correction B."""

    def _search_on(self, task):
        search = self.searching
        if "before" not in search:
            # first call of this search: the side copy has learned nothing yet, and the tasks
            # already listed are the doubted ones carried over from the stay
            search["before"] = search["left"][1]
            search["doubted"] = len(search["tasks"])
        super()._search_on(task)

    def _settle(self, index, tasks):
        if not _returning(self, index) or "before" not in self.searching:
            return super()._settle(index, tasks)
        before, doubted = self.searching["before"], self.searching["doubted"]
        pending = list(self.pend[index])        # untouched while she searched
        mark = len(self.events)
        super()._settle(index, tasks)
        if not _false_alarm_happened(self, index, mark):
            return                              # a subclass resolved the search another way
        self.worlds[index] = before
        self.pend[index] = pending
        for task in tasks[doubted:]:            # as every other settlement files a search
            if self._classify(index, task) not in BAD:
                self._add(index, task)
        self.history = [[fork(self.worlds[index]), 0.0]]


class PreSearchStayed(PreSearch):
    """Correction B', tested after B failed Stage XVI recovery (A2, 16 tasks against 15).

    B leaves out search tasks that contradict the pre-search view, so a real rule change met
    during the search is lost and must be learned again. B' instead files the search exactly as
    if she had never left: from the pre-search view, every search task is added through the
    ordinary settled path (`Verified._add`): judged against the view as it stood before that
    task, then learned; a contradicting task resets the unverified list, as it does while
    settled. What she learned is kept; nothing is judged against a copy that already holds it.
    """

    def _settle(self, index, tasks):
        if not _returning(self, index) or "before" not in self.searching:
            return super(PreSearch, self)._settle(index, tasks)
        before, doubted = self.searching["before"], self.searching["doubted"]
        pending = list(self.pend[index])
        mark = len(self.events)
        super(PreSearch, self)._settle(index, tasks)
        if not _false_alarm_happened(self, index, mark):
            return
        self.worlds[index] = before
        self.pend[index] = pending
        for task in tasks[doubted:]:
            self._add(index, task)
        self.history = [[fork(self.worlds[index]), 0.0]]


class FalseAlarmUnretained:
    """Correction A (narrow)."""

    def _settle(self, index, tasks):
        returning = _returning(self, index)
        old = list(self.pend[index]) if returning else []
        mark = len(self.events)
        super()._settle(index, tasks)
        if not returning or not _false_alarm_happened(self, index, mark):
            return
        offered = {id(task) for task in tasks}
        kept = {id(entry) for entry in old}     # entries filed before the search keep their origin
        self.pend[index] = [Admitted(e) if id(e[0]) in offered and id(e) not in kept else e
                            for e in self.pend[index]]
        del old

    def _leave(self, index):
        # an admitted entry is treated as contradicting: no retention path keeps it
        self.pend[index] = [(e[0], "foreign") if isinstance(e, Admitted) else e
                            for e in self.pend[index]]
        super()._leave(index)


class FixB(PreSearch, Fixed):
    pass


class FixA(FalseAlarmUnretained, Fixed):
    pass


class FixAB(FalseAlarmUnretained, PreSearch, Fixed):
    pass


class FixB2(PreSearchStayed, Fixed):
    pass


class FixAB2(FalseAlarmUnretained, PreSearchStayed, Fixed):
    pass


class RoutingB(PreSearch, EvidenceRouting):
    pass


class RoutingA(FalseAlarmUnretained, EvidenceRouting):
    pass


class RoutingAB(FalseAlarmUnretained, PreSearch, EvidenceRouting):
    pass


CLASSES = dict(fixb=FixB, fixa=FixA, fixab=FixAB, fixb2=FixB2, fixab2=FixAB2,
               erb=RoutingB, era=RoutingA, erab=RoutingAB)
