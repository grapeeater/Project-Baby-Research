"""Stage XIII's learner with one behaviour changed: an unproven belief is tested, not obeyed.

While learning, only a proven prerequisite is completed first. A merely believed one is first
challenged: try the target with it still open. Success disproves the belief; failure, followed by
a success once it is completed, proves it. A test is worth making when the choice is likely
enough to be informative, and safe because after one failed attempt in an episode she goes back
to following her beliefs (a task allows two spare actions). No probability counts as proof.

Her stated confidence now requires every surviving explanation to agree, as Stage XIII's protocol
said in words.
"""
import numpy as np

from stage12.learner import ANY, TOP, column, pair_id
from stage13.learner import Learner as Stage13, Tiered, vote_each


class Testing(Stage13):
    def start(self, scene):
        super().start(scene)
        self.refuted = False          # a challenge has already failed in this episode

    def _worth_testing(self, i, dials):
        scores = self.contexts[self.current].scores(dials[i], self.scene.targets[i])
        return max(scores) >= 0.5

    def _resolve(self, dials, done, i, path):
        if dials[i] == TOP or i in path:
            return None
        failed = self.tried.get((i, dials[i], done), 0)
        if dials[i] > 0:              # it has advanced, so nothing blocks it
            return i if failed != ANY else None
        targets = self.scene.targets
        others = sorted((j for j in range(len(dials)) if j != i and dials[j] < TOP),
                        key=lambda j: -self._needs(i, j))
        for j in others:
            p = self._needs(i, j)
            if self.frozen:
                follow = p > 0.5
            else:
                proven = pair_id(targets[i], targets[j]) in self.relations.yes
                follow = proven or (p > 0.5 and (self.refuted or not self._worth_testing(i, dials)))
            if follow or (failed and p > 0.25) or (failed == ANY and p > 0):
                found = self._resolve(dials, done, j, path | {i})
                if found is not None:
                    return found
        return i if failed != ANY else None

    def observe(self, before, action, advanced):
        i = action[0]
        if not advanced and before[i] == 0 and any(
                j != i and before[j] < TOP and self._needs(i, j) > 0.5
                for j in range(len(before))):
            self.refuted = True       # the challenge did not succeed
        super().observe(before, action, advanced)

    def unanimous(self, pair):
        """Do all surviving explanations say the same about this pair?"""
        relations = self.relations
        if pair in relations.yes or pair in relations.no:
            return True
        if not relations.yes:
            return False
        said = []
        parts = relations.hypotheses()
        if len(parts):
            truth = column([pair])[:, 0]
            said.extend(np.where(parts >= 0, truth[np.clip(parts, 0, None)], True).all(1))
        for cells, good, bad in relations.lookups():
            cell = cells[pair]
            said.extend([True] if good[cell] else [False] if bad[cell] else [True, False])
        if not said:
            built = relations.broader()
            if built is None or not len(built[0]):
                return False
            said.extend(vote_each(built[0], built[1], [pair])[:, 0])
        return all(said) or not any(said)

    def confident(self, scene):
        targets = scene.targets
        if self.relations.tier() == 0 and any(
                pair_id(t, u) not in self.relations.yes | self.relations.no
                for t in targets for u in targets if t != u):
            return False
        if not all(self.unanimous(pair_id(t, u)) for t in targets for u in targets if t != u):
            return False
        context = self.contexts[self.current]
        needed, stack = set(scene.goals), list(scene.goals)
        while stack:
            i = stack.pop()
            for j in range(len(targets)):
                if j not in needed and j != i and \
                        self.relations.probability(targets[i], targets[j]) > 0.5:
                    needed.add(j)
                    stack.append(j)
        return all(max(context.scores(step, targets[i])) >= 0.9
                   for i in needed for step in (0, 1))
