"""Isolated Stage XVIII-c experiments on attribution and memory routing."""
from stage12.learner import TOP
from stage18.learner import MATURE, NOVEL, PLAUSIBLE
from stage18b.learner import BAD, MOST_PENDING
from stage18c.learner_fix import Fixed
from stage18c.learner_route import unambiguous


class SearchEvidence(Fixed):
    def _guard_search_return(self, index):
        return True

    def _settle(self, index, tasks):
        search = self.searching
        disputed_return = (search and search["left"][0] == index
                           and self._guard_search_return(index)
                           and any(self._classify(index, task) in BAD for task in tasks))
        if not disputed_return:
            return super()._settle(index, tasks)

        # A return can reuse the working copy for action. It cannot make the search
        # observations qualify for verification by scoring them against that same copy.
        previous = list(self.stash[2])
        super()._settle(index, [])
        self.pend[index] = (previous + [(task, "ambiguous") for task in tasks])[-MOST_PENDING:]


class CorroboratedSwitch(Fixed):
    """An accelerated switch needs a correct prediction from the destination memory."""

    def _can_switch_quickly(self, index):
        return self.held[index][0] > 0


class EstablishedTieBreak(Fixed):
    """Use agreement among plausible memories to break equal choice scores."""

    def choose(self, dials, locked=frozenset()):
        action = super().choose(dials, locked)
        if action is None or self.challenge is not None or len(self.worlds) < 2:
            return action
        target, choice = action
        done = tuple(step == TOP for step in dials)
        if self.tried.get((target, dials[target], done), 0):
            return action
        key = dials[target], self.scene.targets[target]
        scores = self.contexts[self.current].scores(*key)
        if scores[choice] != max(scores) or scores.count(scores[choice]) < 2:
            return action
        plausible = [index for index in range(len(self.worlds)) if not self.broken[index]]
        if not plausible:
            return action
        best = max(self._standing(index) for index in plausible)
        choices = {unambiguous(self.core[index], key) for index in plausible
                   if self._standing(index) >= best - PLAUSIBLE}
        choices.discard(None)
        if len(choices) == 1:
            preferred = choices.pop()
            if scores[preferred] == scores[choice]:
                return target, preferred
        return action


class AdoptionHistory(Fixed):
    """Track which memories came from search rather than a branch."""

    def __init__(self, arm="baby"):
        super().__init__(arm)
        self.adopted = set()

    def _adopt(self, scratch):
        super()._adopt(scratch)
        self.adopted.add(self.ids[self.home])

    def _drop(self, index):
        self.adopted.discard(self.ids[index])
        super()._drop(index)


class AdoptedMemoryEvidence(AdoptionHistory):
    """Leave a newly adopted memory via normal search until it establishes choices."""

    def _follows_task(self, task):
        if self.ids[self.home] in self.adopted and not self._verified(self.core[self.home]):
            return False
        return super()._follows_task(task)


class AccumulatedSettlement(Fixed):
    """Use the ordinary accumulated evidence rule for settlement between tasks."""

    SWITCH_LEAD = False


class UnverifiedAdoptionSearch(SearchEvidence, AdoptionHistory):
    """Do not certify disputed search evidence in a new, still unverified adoption."""

    def _guard_search_return(self, index):
        return self.ids[index] in self.adopted and not self._verified(self.core[index])


class SearchSuffix(Fixed):
    """Use only the uncontradicted suffix against the memory before the search."""

    def _settle(self, index, tasks):
        if not self.searching or self.searching["left"][0] != index:
            return super()._settle(index, tasks)
        classified = [(task, self._classify(index, task)) for task in tasks]
        last_conflict = max((i for i, (_, kind) in enumerate(classified) if kind in BAD), default=-1)
        if last_conflict < 0:
            return super()._settle(index, tasks)
        # Keep the side copy to act from. Apply the existing pending reset at the
        # last contradiction as judged by the pre-search view.
        super()._settle(index, [])
        self.pend[index] = classified[last_conflict:][-MOST_PENDING:]


class EvidenceReturn(AdoptionHistory):
    """Prefer the better supported explanation to a contradicted young adoption."""

    def _settle(self, index, tasks):
        search = self.searching
        if (search and search["left"][0] == index and self.ids[index] in self.adopted
                and not self._verified(self.core[index]) and search["cum"][index] < 0
                and search["scratch_cum"] >= max(0, *search["cum"]) + NOVEL
                and any(self._classify(index, task) in BAD for task in tasks)):
            return self._adopt(search["scratch"])
        return super()._settle(index, tasks)


class DiscriminatingFollow(Fixed):
    """Change home only when a successful choice separated the two memories."""

    def _follows_task(self, task):
        if not super()._follows_task(task):
            return False
        home, other = self.worlds[self.home], self.worlds[self.acting]
        return any(unambiguous(other, key) == choice
                   and unambiguous(home, key) not in (None, choice)
                   for key, choice in self._shown_by(task))


class EvidenceRouting(EvidenceReturn, DiscriminatingFollow):
    """Use distinguishing evidence when resolving searches and following memories."""


class VerifiedChoiceFirst(EvidenceRouting):
    """Use an established choice while the current task still supports it."""

    def choose(self, dials, locked=frozenset()):
        action = super().choose(dials, locked)
        if action is None or self.acting is None or self.challenge is not None:
            return action
        target, choice = action
        step = dials[target]
        key = step, self.scene.targets[target]
        kept = unambiguous(self.core[self.acting], key)
        done = tuple(value == TOP for value in dials)
        if kept is None or kept == choice or self.tried.get((target, step, done), 0):
            return action
        if any(shown_key == key and shown != kept
               for shown_key, shown in self._shown_by((self.scene, self.log))):
            return action
        return target, kept


class VerifiedRetry(EvidenceRouting):
    """Before leaving a plausible memory, test its established alternative once."""

    def _verified_retry(self):
        index = self.acting
        if index is None or self.broken[index] or not self.log:
            return None
        entry = self.log[-1]
        if entry[0] != "act" or entry[3] or entry[4] is not None:
            return None
        _, before, (target, choice), _, _, _ = entry
        step = before[target]
        kept = unambiguous(self.core[index], (step, self.task_scene.targets[target]))
        done = tuple(value == TOP for value in before)
        tried = self.tried.get((target, step, done), 0)
        if kept is None or kept == choice or tried & (1 << kept):
            return None
        return before, target, kept

    def _reconsider(self):
        if self._verified_retry() is None:
            super()._reconsider()

    def choose(self, dials, locked=frozenset()):
        retry = self._verified_retry()
        if retry is not None:
            before, target, choice = retry
            if tuple(dials) == tuple(before) and target not in locked:
                self.locked, self.challenge = locked, None
                return target, choice
        return super().choose(dials, locked)
