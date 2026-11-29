"""The Stage XVb learner, which after a failure tries what another memory has verified.

A verified choice can fail because something blocks the target or because the rules have changed
back to a set she knows. When the first cannot be ruled out she does not switch memories, and used
to work through the other choices blindly. Now the next choice for that target is the one another
memory has verified for the same dial and attributes. If it advances, the existing contradiction
rule switches to that memory. Nothing changes while there is one memory or before a failure.
"""
from stage11.env import TOP
from stage15b.learner import Knowing


class Returning(Knowing):
    def choose(self, dials):
        action = super().choose(dials)
        if action is None:
            return None
        target = action[0]
        done = tuple(d == TOP for d in dials)
        failed = self.tried.get((target, dials[target], done), 0)
        if failed:
            key = dials[target], self.scene.targets[target]
            for index, memory in enumerate(self.contexts):
                known = memory.own.get(key, 0)
                if index != self.current and known and not known & (known - 1) \
                        and not failed & known:
                    return target, known.bit_length() - 1
        return action
