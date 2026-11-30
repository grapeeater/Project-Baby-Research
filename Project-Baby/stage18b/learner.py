"""Stage XVIII-b learner: what she has verified and what she only supposes are kept apart.

Every memory has two parts.

- Established: facts from tasks that later tasks showed to belong to this memory's world. Only
  these count as knowledge, are lent to a new world, and survive her leaving a mature memory.
- Unverified: the tasks learned since. She acts on established and unverified together (the
  "view", which is what the Stage XVIII learner calls the memory).

A task is judged against the memory before it is added:

- foreign: it contradicts a proven fact;
- mismatch: a verified choice it tests does not hold (within one world a verified choice always
  does, so this is a changed law or another world);
- surprising: a verified choice failed although nothing unfinished was suspected of blocking;
- clean: none of these, and at least `TESTED` verified choices were tested and held;
- silent: none of these, and too little tested to say.

Earlier unverified tasks become established only when all of these hold:

1. `STREAK` clean tasks in a row follow them (`YOUNG_STREAK` while little is established);
2. no foreign or mismatching task came between (one of those cuts the chain);
3. the later clean tasks, with what is already established, do not contradict the choices they
   showed (hindsight); a silent task also needs one of its choices borne out;
4. every other memory with something in it is contradicted by that task or one of the next
   `WINDOW`: while another memory explains the same tasks as well, the question stays open;
5. a mature memory has not just been surprised repeatedly (`SURPRISES` within `RECENT` tasks).

While she does not know where she is, memories are used as the Stage XVIII learner uses them.
When she moves to another world, what was unverified in a mature memory she left is thrown away. A young memory keeps
the tasks that agreed with it, to act on, but they are never established: a run of agreeing tasks
must lie within one stay. What she learned while she did not know where she was is offered to a
memory task by task, and a task that does not agree with it is left out; except that on deciding
she is still where she was, she takes up the side copy that learned them all, as before, still
unverified.

With one memory and no doubt she acts exactly as the Stage XVII learner.
"""
from stage12.learner import TOP, pair_id
from stage18.learner import (ALARM, CONFIRM, MATURE, MAX_WORLDS, RIVAL, Persisting, fork,
                             two_worlds, vetted)

STREAK = 8         # clean tasks in a row that must follow before earlier ones are established
YOUNG_STREAK = 8   # the same while little is established
TESTED = 2         # verified choices a task must test, all holding, to count as clean
LAG = 1            # a young memory left behind does not keep its latest task
WINDOW = 12        # tasks within which every rival memory must have been contradicted
RECENT, SURPRISES = 30, 2   # this many surprises this recently: nothing is established
MOST_PENDING = 60  # unverified tasks kept per memory
RIVAL_SIZE = 8     # verified choices before another memory counts as an explanation to rule out
BAD = ("foreign", "mismatch")
# never established; "earlier": from before she last left; "ambiguous": acted from another memory
UNFIT = BAD + ("earlier", "ambiguous")


class Verified(Persisting):
    def __init__(self, arm="baby"):
        super().__init__(arm)
        self.core = [fork(self.worlds[0])]      # established part of each memory
        self.pend = [[]]                # unverified tasks of each memory: (task, class)
        self.ids = [0]                  # a serial number per memory, for the record only
        self.serial = 0
        self.acted = 0                  # serial of the memory the last task was acted from
        self.stash = None               # the memory just doubted: (index, None, pending)

    def _new_memory(self):
        """As before, but only established knowledge is offered to a new world to borrow from."""
        views = self.worlds
        if hasattr(self, "core"):
            self.worlds = self.core
        made = super()._new_memory()
        self.worlds = views
        return made

    # ---- what counts as knowledge ------------------------------------------------------
    def established(self):
        return list(self.core)

    def finish(self, level, solved, size):
        self.acted = None if self.acting is None else self.ids[self.acting]
        super().finish(level, solved, size)

    def hypotheses(self):
        extra = ([self.searching["scratch"], self.searching["left"][1]] if self.searching else [])
        return list(self.worlds) + extra

    # ---- does a task belong to a memory? -----------------------------------------------
    def _classify(self, index, task, view=None):
        """"foreign", "mismatch", "surprising", "clean" or "silent"."""
        view = self.worlds[index] if view is None else view
        core = self.core[index] if index is not None else view
        mature = self._verified(core) >= MATURE
        base = core if mature else view
        scene, entries = task[0], task[1]
        targets = scene.targets
        tested = held = 0
        surprising = False
        failed = {}
        done = None
        for entry in entries:
            if entry[0] == "locks":
                _, finished, newly, spared = entry
                for memory in (core, view):
                    if self._lock_conflict(memory, scene, finished, newly, spared):
                        return "foreign"
                continue
            _, before, (i, choice), advanced = entry[:4]
            step, attrs = before[i], targets[i]
            key = step, attrs
            shown = {c.own[key] for memory in (core, view) for c in memory["contexts"]
                     if key in c.own and not c.own[key] & (c.own[key] - 1)}
            open_pairs = {pair_id(attrs, other) for j, other in enumerate(targets)
                          if j != i and before[j] < TOP}
            if step == 0 and advanced:
                for memory in (core, view):
                    if open_pairs & memory["relations"].yes:
                        return "foreign"
                    # it failed before and works now, with nothing it needs finished in between
                    if any(earlier - open_pairs <= memory["relations"].no
                           for earlier in failed.get((i, choice), [])):
                        return "foreign"
            if advanced and shown:
                tested += 1
                held += (1 << choice) in shown
            if not advanced and step == 0:
                failed.setdefault((i, choice), []).append(open_pairs)
            if not advanced and (1 << choice) in shown and mature:
                relations = base["relations"]
                if step or not any(p in relations.yes or (p not in relations.no and
                                   relations.probability(attrs, targets[j]) > 0.5)
                                   for j, other in enumerate(targets) if j != i and before[j] < TOP
                                   for p in (pair_id(attrs, other),)):
                    surprising = True
        if held < tested:
            return "mismatch"
        if surprising:
            return "surprising"
        return "clean" if tested >= TESTED else "silent"

    @staticmethod
    def _shown_by(task):
        """[(choice-rule key, choice)] for every advance in a task."""
        scene, entries = task[0], task[1]
        return [((e[1][e[2][0]], scene.targets[e[2][0]]), e[2][1])
                for e in entries if e[0] == "act" and e[3]]

    # ---- establishing ------------------------------------------------------------------
    def _establish(self, index):
        """Move into the established part every task that enough clean tasks have followed."""
        pending = self.pend[index]
        clean, upto = 0, None
        needed = STREAK if self._verified(self.core[index]) >= MATURE else YOUNG_STREAK
        for position in range(len(pending) - 1, -1, -1):
            kind = pending[position][1]
            if kind == "clean":
                clean += 1
                if clean >= needed:
                    upto = position          # only what the whole run followed
                    break
            elif kind != "silent":
                break
        if not upto:
            return
        core = self.core[index]
        if (self._verified(core) >= MATURE
                and sum(kind == "surprising" for _, kind in pending[-RECENT:]) >= SURPRISES):
            return
        later = {}          # choices seen by established knowledge and by the later clean tasks
        for context in core["contexts"]:
            for key, mask in context.own.items():
                if not mask & (mask - 1):
                    later.setdefault(key, set()).add(mask.bit_length() - 1)
        for task, kind in pending[upto:]:
            if kind == "clean":
                for key, choice in self._shown_by(task):
                    later.setdefault(key, set()).add(choice)
        accepted = []
        contradicts = {}
        for position in range(upto - 1, -1, -1):
            task, kind = pending[position]
            if not self._rivals_ruled_out(index, position, contradicts):
                continue
            if kind in UNFIT:
                continue
            seen = self._shown_by(task)
            known = [choice in later[key] for key, choice in seen if key in later]
            if all(known) and (kind != "silent" or known):
                accepted.append(task)
                if kind == "clean":
                    for key, choice in seen:
                        later.setdefault(key, set()).add(choice)
        for task in reversed(accepted):
            candidate = self._learn_into(core, task)
            if not two_worlds(candidate):
                core = candidate
        self.core[index] = core
        del pending[:upto]

    def _rivals_ruled_out(self, index, position, contradicts):
        """Could another memory with something in it explain this task's stretch as well? Each must
        be contradicted by this task or one of the `WINDOW` after it; otherwise the question of
        where she was is still open."""
        for other, view in enumerate(self.worlds):
            if other == index or self._verified(view) < RIVAL_SIZE:
                continue
            for at in range(position, min(len(self.pend[index]), position + WINDOW)):
                if (other, at) not in contradicts:
                    contradicts[other, at] = self._classify(other, self.pend[index][at][0],
                                                            view) in BAD
                if contradicts[other, at]:
                    break
            else:
                return False
        return True

    def _add(self, index, task, learned=None):
        """Add a task to a memory's view as unverified."""
        kind = self._classify(index, task)
        self.worlds[index] = (self._learn_into(self.worlds[index], task) if learned is None
                              else learned)
        if kind in BAD:
            # what came before is no longer shown to be one world with this memory
            self.pend[index] = []
        self.pend[index].append((task, kind))
        del self.pend[index][:-MOST_PENDING]
        return kind

    def _leave(self, index):
        """She has moved to another world. The memory left goes back to what is established; a
        young one also keeps, still unverified, the tasks that agreed with it, but not the
        latest."""
        young = self._verified(self.core[index]) < MATURE
        kept = [e for e in self.pend[index][:-LAG] if e[1] not in BAD] if young else []
        view = fork(self.core[index])
        for task, _ in kept:
            view = self._learn_into(view, task)
        self.pend[index] = [(task, "earlier") for task, _ in kept]
        self.worlds[index] = view

    # ---- staying, leaving, settling ----------------------------------------------------
    def _stay_or_leave(self, task):
        home = self.home
        value = self.fit[home]
        young = self._verified(self.worlds[home]) < MATURE
        self.doubt = min(0.0, self.doubt + value)
        if self.acting == home and self._clash(self._collect(), self.worlds[home]):
            self.broken[home] = True
        for index in range(len(self.worlds)):
            if index != home:
                gain = 0.0 if self.broken[index] else self.fit[index] - value
                self.rival[index] = max(0.0, self.rival.get(index, 0.0) + gain)
        others = sorted(((lead, i) for i, lead in self.rival.items()
                         if i < len(self.worlds) and not self.broken[i] and self.fit[i] > 0),
                        reverse=True)
        if others and others[0][0] >= RIVAL and self.doubt < 0:
            self._depart()
            self._settle(others[0][1], [task])
            return
        mixed = two_worlds(self._collect() if self.acting == home else self.worlds[home])
        if mixed or self.broken[home] or (self.doubt <= -ALARM and not young):
            earlier_doubts, departed = self.doubtful, self.worlds[home]
            if mixed and self.confirmed is not None and not two_worlds(self.confirmed):
                departed = fork(self.confirmed)
            elif self.acting != home or self.broken[home]:
                departed = fork(departed)
            self._depart()
            self.searching = dict(cum=[0.0] * len(self.worlds), tasks=[], scratch_cum=0.0,
                                  scratch=self._new_memory(),
                                  held=[[0, 0] for _ in self.worlds],
                                  left=[home, departed])
            self.events.append("search")
            search = self.searching
            for earlier, fit in earlier_doubts:
                search["tasks"].append(earlier)
                for i, v in enumerate(fit):
                    search["cum"][i] += v
                search["scratch"] = self._learn_into(search["scratch"], earlier)
            self._search_on(task)
            return
        if young:
            self.doubt = 0.0
        if self.doubt == 0.0:
            self.doubtful = []
        else:
            self.doubtful.append((task, list(self.fit)))
        if self.confirmed is None:
            self.confirmed = fork(self.worlds[home])
        if self.acting == home or young:
            self._add(home, task, self._collect() if self.acting == home else None)
            self._establish(home)
        elif value >= 0:
            # She acted on it from another memory, so it is ambiguous: supposed here as before,
            # never established.
            self.worlds[home] = self._learn_into(self.worlds[home], task)
            self.pend[home] = (self.pend[home] + [(task, "ambiguous")])[-MOST_PENDING:]
        # What she judges the world by (not what counts as knowledge): the Stage XVIII rule, the
        # latest state of the memory that later evidence supported.
        for entry in self.history:
            entry[1] += value
        for index in range(len(self.history) - 1, -1, -1):
            if self.history[index][1] >= CONFIRM and vetted(self.history[index][0], self.confirmed):
                self.confirmed = self.history[index][0]
                del self.history[:index + 1]
                break
        self.history.append([fork(self.worlds[home]), 0.0])
        del self.history[:-8]

    def _depart(self):
        doubted = [task for task, _ in self.doubtful]
        self.stash = (self.home, None,
                      [e for e in self.pend[self.home] if all(e[0] is not t for t in doubted)])
        # While she does not know where she is, the memory is used as the Stage XVIII learner
        # would use it: at its latest confirmed state.
        if self.confirmed is not None:
            self.worlds[self.home] = fork(self.confirmed)
        self.history, self.doubt, self.rival, self.doubtful = [], 0.0, {}, []

    def _settle(self, index, tasks):
        left = self.searching.get("left") if self.searching else None
        self.home, self.searching = index, None
        self.confirmed = fork(self.worlds[index])
        # Back to the memory she just left (a false alarm, or the same world with a changed law):
        # as the Stage XVIII learner, she takes up the side copy that also learned the search's
        # tasks. All of it is unverified except what was already established.
        if left and left[0] == index:
            self.events.append("false alarm")
            self.worlds[index] = left[1]
            pending = list(self.stash[2])
            for task in tasks:
                kind = self._classify(index, task)
                pending = [] if kind in BAD else pending
                pending.append((task, kind))
            self.pend[index] = pending[-MOST_PENDING:]
        else:
            if self.stash is not None and self.stash[0] != index:
                self._leave(self.stash[0])
            for task in tasks:              # only tasks that agree with another memory
                if self._classify(index, task) not in BAD:
                    self._add(index, task)
        self.stash = None
        self.history, self.doubt = [[fork(self.worlds[index]), 0.0]], 0.0
        self.rival, self.doubtful = {}, []
        self.events.append("settle")

    def _adopt(self, scratch):
        """A new world. Its memory is built again from the search's tasks, leaving out any that do
        not agree with those before it. Nothing in it is established yet."""
        tasks = self.searching["tasks"]
        self.searching = None
        self._leave(self.stash[0])
        self.stash = None
        for i in range(len(self.worlds) - 1, -1, -1):       # memories that hold nothing
            if not self._verified(self.worlds[i]) and not self._verified(self.core[i]):
                self._drop(i)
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
            self._drop(min(range(len(self.worlds) - 1),
                           key=lambda i: self._verified(self.core[i])))
            self.events.append("forgot")
        self.confirmed = None
        self.history, self.doubt, self.rival, self.doubtful = [], 0.0, {}, []
        self.events.append("new")

    def _drop(self, index):
        del self.worlds[index], self.core[index], self.pend[index], self.ids[index]
        self.home -= self.home > index
