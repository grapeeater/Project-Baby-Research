"""Why did D stay in A's memory in the lifetime that failed Stage XVIII-b's P6?

The learner searches when a settled memory is contradicted.  The search ends either by taking an
old memory back (`settle`) or by keeping the scratch as a new world (`adopt`).  This traces the
numbers behind that decision, so the fix can be aimed at the decision rather than guessed at.

Used worlds only.

py -3.12 -m stage18c.trace_search [seed]
"""
import sys

from stage18.run import scene_for, train
from stage18b import study
from stage18b.learner import Verified

KEY = ["q7", "q8", "q9", "q10"]


class Traced(Verified):
    """Prints what the search saw when it decided."""

    def _search_on(self, task):
        search = self.searching
        if search is None:
            return super()._search_on(task)
        search["tasks"].append(task)
        for i in range(len(self.worlds)):
            search["cum"][i] += self.fit[i]
        search["scratch_cum"] += self.scratch_fit
        search["scratch"] = self._learn_into(search["scratch"], task)
        search["left"][1] = self._learn_into(search["left"][1], task)
        for i, memory in enumerate(self.worlds):
            if self.broken[i] or self._clash(search["scratch"], memory):
                search["cum"][i] = -1000.0
        ranked = sorted(((v, i) for i, v in enumerate(search["cum"])), reverse=True)
        best, index = ranked[0]
        second = ranked[1][0] if len(ranked) > 1 else -5
        mine, count = search["scratch_cum"], len(search["tasks"])
        home = search["left"][0]
        right, judged = search["held"][home]
        print(f"  search task {count}: cum home {search['cum'][home]:.2f} best {best:.2f}"
              f" (memory {index}) second {second:.2f} scratch {mine:.2f}"
              f" | home judged {judged} held {right}"
              f" | share {right / judged if judged else 0:.2f}")
        return super()._search_on(task)


def main(seed=99006):
    worlds, labels, _, _ = study.four("sealed", KEY, seed)
    learner = Traced("baby")
    seen = [set() for _ in worlds]
    for visit, w in ((0, 0), (1, 1), (2, 2), (3, 0), (4, 3)):
        print(f"visit {visit} in {labels[w]}")
        for index in range(120):
            before = learner.events[-1] if learner.events else None
            train(learner, worlds[w], scene_for(worlds[w], labels[w], seed, visit, index),
                  seen[w])
            if learner.events and learner.events[-1] != before:
                print("   event", learner.events[-1], "home", learner.home,
                      "memories", len(learner.worlds))
            if learner.searching and index % 20 == 0:
                pass
    print("events", learner.events)
    print("memories", len(learner.worlds), "home", learner.home)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 99006)
