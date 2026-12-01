"""Stage XVIII-c learner: while it is open which world she is in, a memory verifies nothing new.

The Stage XVIII-b failure
-------------------------
World D has A's prerequisites and locks and shares about half of A's choices. In one lifetime she
stayed in A's memory throughout D and opened a second choice law there; at D task 93 four rules of
that law became established knowledge of A's memory, one of them false for A.

Why no agreement threshold can fix it
-------------------------------------
On that lifetime D's law agreed with A's on 30 of 56 comparable choices at D task 19 and on 53 of
120 at the end: 44 to 54 percent. A rule change inside one world keeps about half. What she can see
does not say which of the two it is.

The rule
--------
Once a memory is mature, nothing new becomes established in it while the rules she acts on hold a
choice that no established law of that memory holds for the same situation. Inside one unchanged
world that never happens, because a choice rule does not vary there. The waiting tasks stay
unverified: she still acts on them, they are counted as assumptions, and they are discarded when
she leaves, as Stage XVIII-b already does with everything unverified.

Nothing else differs from Stage XVIII-b. No constant is added.

The cost: a real rule change inside one world also never becomes established knowledge in a mature
memory. She uses it while she stays, and has to learn it again after living elsewhere.
"""
from stage18.learner import MATURE
from stage18b.learner import Verified


def settled(memory):
    """((step, attributes), choice bit) for every choice rule a memory holds as one choice."""
    return [(key, mask) for context in memory["contexts"] for key, mask in context.own.items()
            if mask and not mask & (mask - 1)]


def disputed(core, view):
    """Does `view` hold a choice that no established law holds for the same situation?"""
    known = {}
    for key, mask in settled(core):
        known[key] = known.get(key, 0) | mask
    return any(key in known and not known[key] & mask for key, mask in settled(view))


class Contextual(Verified):
    def _open(self, index):
        """Is it open whether this memory's recent tasks belong to its world?"""
        core = self.core[index]
        return self._verified(core) >= MATURE and disputed(core, self.worlds[index])

    def _establish(self, index):
        if not self._open(index):
            super()._establish(index)
