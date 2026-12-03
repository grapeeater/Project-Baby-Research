"""Narrow paired diagnostic for previously used look-alike and changed-rule cases."""
import argparse
import json
from pathlib import Path

from stage18c import dev_near, dev_route
from stage18c.learner_branch import Branching
from stage18c.learner_fix import Fixed


def observed(base, records):
    class Logged(base):
        def start(self, scene):
            super().start(scene)
            if scene is None:
                return
            self.diagnostic = dict(
                frozen=self.frozen, targets=scene.targets, goals=scene.goals,
                home=self.ids[self.home], start=self.serial_of(self.acting),
                choices=[self._verified(w) for w in self.worlds],
                established=[self._verified(c) for c in self.core],
                pending=[len(tasks) for tasks in self.pend],
                ids=list(self.ids), search=bool(self.searching), switches=[],
                identified=self.serial_of(self.identified), observations=[])
            records.append(self.diagnostic)

        def serial_of(self, index):
            return self.ids[index] if index is not None else None

        def observe(self, before, action, advanced):
            if self.frozen:
                self.diagnostic["observations"].append(
                    [list(before), action, bool(advanced), self.serial_of(self.acting)])
            return super().observe(before, action, advanced)

        def _switch(self, index):
            self.diagnostic["switches"].append(
                [len(self.log), self.serial_of(self.acting), self.serial_of(index),
                 list(self.fit), list(self.broken)])
            super()._switch(index)

        def finish(self, level, solved, size):
            fit, acted, events = list(self.fit), self.serial_of(self.acting), len(self.events)
            super().finish(level, solved, size)
            self.diagnostic.update(solved=bool(solved), fit=fit, acting=acted,
                                   final_home=self.ids[self.home], events=self.events[events:])
    return Logged("baby")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("near", "back"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--key", default="q7,q8,q9,q10")
    parser.add_argument("--seed", type=int, default=990102)
    parser.add_argument("--share", type=float, default=.6)
    parser.add_argument("--candidate", default="branch")
    args = parser.parse_args()
    candidate = Branching if args.candidate == "branch" else type(dev_route.make(args.candidate))
    arms = {"fix": Fixed, args.candidate: candidate}
    with args.output.open("x", encoding="utf-8") as out:
        for arm, learner in arms.items():
            records = []
            if args.mode == "near":
                dev_near.c_tests.make = lambda _: observed(learner, records)
                result = dev_near.c_tests.run_near((args.key.split(","), args.seed, args.share, arm))
            else:
                dev_route.make = lambda _: observed(learner, records)
                result = dev_route.run_back(("f6", "alpha", 73001, arm))
            out.write(json.dumps(dict(arm=arm, result=result, tasks=records)) + "\n")
            out.flush()
            print(arm, len(records), flush=True)


if __name__ == "__main__":
    main()
