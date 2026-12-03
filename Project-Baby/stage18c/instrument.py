"""Instrument the candidate learner to log the routing/establishment path for the twin failure.

Run:  py -3.12 -m stage18c.instrument q9,q10,q11,q12 99003
"""
import sys

from stage18.run import scene_for, train, Truth
from stage18b import study as xviiib
from stage18b.facts import facts_of, is_false
from stage18b.run import schedule
from stage18c.learner_route import OpenTurnNoCleanHome


class Logged(OpenTurnNoCleanHome):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.ilog = []

    def _add(self, index, task, learned=None):
        kind = self._classify(index, task)
        r = super()._add(index, task, learned)
        self.ilog.append(("add", self.task_no, index, kind))
        return r

    def _establish(self, index):
        before = len(facts_of(self.core[index]))
        super()._establish(index)
        after = len(facts_of(self.core[index]))
        if after > before:
            self.ilog.append(("establish", self.task_no, index, before, after))
        return None

    def _follows_task(self, task):
        r = super()._follows_task(task)
        if r:
            self.ilog.append(("follow", self.task_no, self.home, self.acting,
                              self._classify(self.home, task),
                              self._classify(self.acting, task)))
        return r

    def _branch(self, index):
        self.ilog.append(("branch", self.task_no, index))
        super()._branch(index)

    def _adopt(self, scratch):
        self.ilog.append(("adopt", self.task_no, self.home))
        super()._adopt(scratch)

    def _leave(self, index):
        self.ilog.append(("leave", self.task_no, index))
        super()._leave(index)

    def _settle(self, index, tasks):
        self.ilog.append(("settle", self.task_no, index))
        super()._settle(index, tasks)


def main(argv):
    key = argv[0].split(",") if argv else ["q9", "q10", "q11", "q12"]
    seed = int(argv[1]) if len(argv) > 1 else 99003
    worlds, labels, twins, twin_labels = xviiib.four("sealed", key, seed)
    truths = [Truth(w) for w in twins]
    learner = Logged("baby")
    seen = [set() for _ in twins]
    owner = []
    task_no = 0
    for number, (w, count, look) in enumerate(schedule("twin")):
        for index in range(count):
            learner.task_no = task_no
            scene = scene_for(twins[w], twin_labels[w], seed, f"twin{number}", index)
            train(learner, twins[w], scene, seen[w])
            while len(owner) < len(learner.worlds):
                owner.append(w)
            task_no += 1
    # print the instrumented log around task 170-180 (the contamination window)
    print(f"key={key} seed={seed} events={ {e: learner.events.count(e) for e in set(learner.events)} }")
    print(f"owners={owner} memories={len(learner.worlds)}")
    print("\n--- log entries task 90-180 ---")
    for entry in learner.ilog:
        if entry[1] is None or not (90 <= entry[1] <= 180):
            continue
        print(entry)
    print("\n--- ALL follow/adopt/branch/leave/settle/establish entries ---")
    for entry in learner.ilog:
        if entry[0] in ("follow", "adopt", "branch", "settle", "establish"):
            print(entry)


if __name__ == "__main__":
    main(sys.argv[1:])
