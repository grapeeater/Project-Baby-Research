"""Record observable task histories and memory writes during the cycle12 failure."""
import argparse
import json
from pathlib import Path

from stage18.run import scene_for, train
from stage18b import study
from stage18b.facts import Truth, facts_of, is_false
from stage18b.run import schedule


class Trace:
    def __init__(self, *args):
        super().__init__(*args)
        self.number = 0
        self.task_numbers = {}
        self.writes = []
        self.promoting = False

    def _stay_or_leave(self, task):
        self.task_numbers[id(task)] = (self.number, task)
        return super()._stay_or_leave(task)

    def _search_on(self, task):
        self.task_numbers[id(task)] = (self.number, task)
        return super()._search_on(task)

    def _settle(self, index, tasks):
        if self.searching and index == self.searching["left"][0]:
            self.writes.append(["return_from_search", self.ids[index], [
                [self.task_numbers.get(id(task), (None,))[0], self._classify(index, task),
                 self._classify(index, task, self.searching["left"][1])]
                for task in tasks], dict(standing=list(self.searching["cum"]),
                                        scratch=self.searching["scratch_cum"],
                                        held=self.searching["held"])])
        return super()._settle(index, tasks)

    def _add(self, index, task, learned=None):
        self.writes.append(["store", self.ids[index], self.task_numbers.get(id(task), (None,))[0],
                            self._classify(index, task)])
        return super()._add(index, task, learned)

    def _learn_into(self, memory, task):
        learned = super()._learn_into(memory, task)
        if self.promoting:
            added = sorted(facts_of(learned) - facts_of(memory))
            self.writes.append(["verify_replay", self.task_numbers.get(id(task), (None,))[0], added])
        return learned

    def _establish(self, index):
        before = facts_of(self.core[index])
        pending = [[self.task_numbers.get(id(task), (None,))[0], kind]
                   for task, kind in self.pend[index]]
        self.promoting = True
        try:
            super()._establish(index)
        finally:
            self.promoting = False
        added = sorted(facts_of(self.core[index]) - before)
        self.writes.append(["establish", self.ids[index], pending, added])


def trace(learner_type, output, limit):
    _, _, worlds, names = study.four("sealed", ["q5", "q7", "q8", "q9"], 99002)
    truths = [Truth(world) for world in worlds[:3]]
    learner = type("TracedLearner", (Trace, learner_type), {})("baby")
    seen = [set() for _ in worlds]
    with output.open("x", encoding="utf-8") as handle:
        for visit, (world, count, _) in enumerate(schedule("cycle12")):
            for index in range(count):
                learner.number += 1
                learner.writes = []
                home_before = learner.ids[learner.home]
                events = len(learner.events)
                scene = scene_for(worlds[world], names[world], 99002, f"cycle12{visit}", index)
                result = train(learner, worlds[world], scene, seen[world])
                wrong = {}
                for serial, core in zip(learner.ids, learner.core):
                    facts = facts_of(core)
                    sets = [sorted(f for f in facts if is_false(t, f))
                            for t in truths[:min(visit + 1, len(truths))]]
                    if sets and min(map(len, sets)):
                        wrong[serial] = sets
                observed = learner.task_numbers.get(next(
                    (key for key, (n, _) in reversed(learner.task_numbers.items()) if n == learner.number),
                    None), (None, None))[1]
                row = dict(task=learner.number, visit=visit, world=world, targets=scene.targets,
                           goals=scene.goals, log=result["log"], observations=observed[1] if observed else [],
                           acting=learner.acted, home_before=home_before, home_after=learner.ids[learner.home],
                           events=learner.events[events:], writes=learner.writes, wrong=wrong)
                handle.write(json.dumps(row, default=lambda obj: sorted(obj)) + "\n")
                handle.flush()
                if learner.number >= limit:
                    return


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=int, default=48)
    parser.add_argument("--arm", choices=("fix", "search", "adoptionsearch", "suffix", "evidencereturn", "evidencerouting"), default="fix")
    args = parser.parse_args()
    from stage18c.dev_route import make
    trace(type(make(args.arm)), args.output, args.limit)
