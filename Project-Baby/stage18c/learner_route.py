"""Stage XVIII-c development learners: evidence-controlled memory routing between related memories.

These are controlled variants of DeepSeek's branching learner, not a registered learner.  The
baseline `learner_branch.py` is left unchanged.  Lineage is metadata only: memories are never
merged, and established knowledge is never copied between them.

The current candidate mechanism in `OpenTurnNoCleanHome` is deliberately broader than
Fable's conservative first correction but narrower than unrestricted routing.  When a task is
acted to its end from a kin memory that fits it better and is not contradicted by it, the settled
memory may follow the task even if the settled memory was merely silent rather than holding a
failed choice.  It may not follow when the settled memory cleanly explains the task: such a task
does not discriminate between the two memories and remains governed by the ordinary ambiguous
memory rule.  A TURN-sized fit advantage is required.  The task then counts in the explaining
memory through ordinary verification.  When Baby leaves a kin memory, agreeing unverified tasks
are retained there as `earlier`; because `earlier` is unfit, they can guide action but can never
become established.  Faster switching reuses Stage XVIII's existing QUICK and LEAD constants
between kin.  `ADOPT_KIN` records when a scratch memory was filed while leaving another memory,
again as lineage only.

Many smaller flag classes remain in this file so the individual controls in the development
record can be rerun.  Several are negative controls, not candidate pieces: reuse, consulting,
growable retention, lead-gated following, exact-only following, and switching outside kin.
"""
from stage12.learner import TOP
from stage18.learner import LEAD, MATURE, QUICK, RIVAL, TURN
from stage18b.learner import BAD, LAG, MOST_PENDING, TESTED, UNFIT, fork
from stage18c.learner import settled
from stage18c.learner_branch import Branching


def single_answers(memory, key):
    """The settled choice masks a memory holds for one choice-rule key."""
    return {c.own[key] for c in memory["contexts"]
            if key in c.own and not c.own[key] & (c.own[key] - 1)}


def unambiguous(memory, key):
    """One choice if every settled answer in this memory is the same, otherwise None."""
    answers = {mask.bit_length() - 1 for mask in single_answers(memory, key)}
    return answers.pop() if len(answers) == 1 else None


class Routed(Branching):
    """Branching with kin lineage and independently switchable routing corrections."""

    FOLLOW = False
    REUSE = False
    CONSULT = False
    RETAIN = False
    SWITCH = False
    SWITCH_LEAD = False
    SWITCH_ALL = False
    ADOPT_KIN = False
    FOLLOW_EXACT = False
    RETAIN_GROW = False
    FOLLOW_LEAD = False
    FOLLOW_SILENT = False
    STORE_ACTING = False
    FOLLOW_NEGATIVE = False
    FOLLOW_TURN = False
    FOLLOW_QUICK = False
    FOLLOW_ACCUM = False
    RETAIN_AMBIGUOUS = True
    FOLLOW_STREAK = 1
    FOLLOW_WIN = 0
    FOLLOW_SPAN = 0
    FOLLOW_STRONG = False
    FOLLOW_COPY = False
    FOLLOW_COPY_CLEAN = False
    FOLLOW_HOME_DISPUTED = False
    FOLLOW_HOME_LIMIT = None
    FOLLOW_PROTECT_YOUNG = False
    FOLLOW_PROTECT_YOUNG_ALL = False
    FOLLOW_NO_CLEAN_HOME = False

    def __init__(self, arm="baby"):
        super().__init__(arm)
        self.kin = set()
        self.follow_seen = None
        self.follow_count = 0
        self.follow_recent = []
        self.route_log = []
        self.finished_count = 0

    def _branch(self, index):
        if self.REUSE and self._reuse_branch(index):
            return
        serial, old = self.serial, self.ids[index]
        super()._branch(index)
        if self.serial != serial:
            self.kin.add(frozenset((old, self.serial)))

    def _is_kin(self, one, other):
        return (one is not None and other is not None and one != other
                and frozenset((self.ids[one], self.ids[other])) in self.kin)

    def _adopt(self, scratch):
        """Optionally record that a scratch memory was filed while leaving another memory.

        This is lineage only, like the branch link: it does not merge the memories or treat them
        as established knowledge about one another.
        """
        left = self.searching["left"][0] if self.ADOPT_KIN and self.searching else None
        left_id = self.ids[left] if left is not None else None
        super()._adopt(scratch)
        if left_id is not None and left_id in self.ids:
            self.kin.add(frozenset((left_id, self.ids[self.home])))

    def _leave(self, index):
        """For kin, optionally keep agreeing unverified tasks without letting them establish.

        This is the same form Stage XVIII-b already uses for a young memory: they are marked
        "earlier", and `earlier` is in UNFIT.  The established part is unchanged; nothing is
        merged or verified by retention itself.
        """
        if not self.RETAIN or not any(self._is_kin(index, other)
                                      for other in range(len(self.worlds))):
            return super()._leave(index)
        kept = [e for e in self.pend[index][:-LAG] if e[1] not in BAD
                and (self.RETAIN_AMBIGUOUS or e[1] != "ambiguous")]
        view = fork(self.core[index])
        for task, _ in kept:
            view = self._learn_into(view, task)
        if self.RETAIN_GROW:
            # Experimental alternative: kin tasks keep their own fit for later verification.
            # `ambiguous` and previous `earlier` entries still can never establish.
            self.pend[index] = list(kept)
        else:
            self.pend[index] = [(task, "earlier") for task, _ in kept]
        self.worlds[index] = view

    # ---- correction 1: the settled memory follows a task finished from explaining kin -------
    def _settled_choice_failed(self, index, task):
        """Did an action fail that was this memory's settled choice for that situation?"""
        scene, entries = task[0], task[1]
        view = self.core[index] if self.FOLLOW_EXACT else self.worlds[index]
        for entry in entries:
            if entry[0] != "act":
                continue
            _, before, (i, choice), advanced = entry[:4]
            if not advanced and (1 << choice) in single_answers(
                    view, (before[i], scene.targets[i])):
                return True
        return False

    def _follows_task(self, task):
        """Fable's first correction, gated strictly enough not to override ordinary searching."""
        home, other = self.home, self.acting
        if (not self.FOLLOW or self.searching is not None or other in (None, home)
                or not self._is_kin(home, other)):
            return False
        kind = self._classify(other, task)
        explains = kind == "clean" if self.FOLLOW_EXACT else kind not in BAD
        if self.FOLLOW_HOME_DISPUTED and self._classify(home, task) in ("clean", "silent"):
            self.follow_seen, self.follow_count = None, 0
            return False
        if self.FOLLOW_NO_CLEAN_HOME and self._classify(home, task) == "clean":
            self.follow_seen, self.follow_count = None, 0
            return False
        if (self.FOLLOW_PROTECT_YOUNG_ALL and self._verified(self.worlds[home]) < MATURE):
            self.follow_seen, self.follow_count = None, 0
            return False
        if (self.FOLLOW_PROTECT_YOUNG and self._verified(self.worlds[home]) < MATURE
                and self._classify(home, task) == "clean"):
            self.follow_seen, self.follow_count = None, 0
            return False
        margin = (LEAD if self.FOLLOW_LEAD else TURN if self.FOLLOW_TURN
                  else QUICK if self.FOLLOW_QUICK else 0.0)
        disputed_home = True if self.FOLLOW_SILENT else self._settled_choice_failed(home, task)
        negative = ((not self.FOLLOW_NEGATIVE or self.fit[home] < 0.0)
                    and (self.FOLLOW_HOME_LIMIT is None or self.fit[home] < self.FOLLOW_HOME_LIMIT))
        gain = self.fit[other] - self.fit[home]
        enough = (self.rival.get(other, 0.0) + gain >= LEAD) if self.FOLLOW_ACCUM else gain > margin
        base = (self.fit[other] > 0.0 and enough and negative and explains and disputed_home)
        if not base:
            if self.FOLLOW_WIN:
                self.follow_recent = (self.follow_recent + [None])[-self.FOLLOW_SPAN:]
            self.follow_seen, self.follow_count = None, 0
            return False
        if self.FOLLOW_WIN:
            self.follow_recent = (self.follow_recent + [other])[-self.FOLLOW_SPAN:]
            strong = self.FOLLOW_STRONG and gain >= LEAD
            if not strong and self.follow_recent.count(other) < self.FOLLOW_WIN:
                return False
            self.follow_recent = []
            self.follow_seen, self.follow_count = None, 0
            return True
        if self.follow_seen == other:
            self.follow_count += 1
        else:
            self.follow_seen, self.follow_count = other, 1
        strong = self.FOLLOW_STRONG and gain >= LEAD
        if not strong and self.follow_count < self.FOLLOW_STREAK:
            return False
        self.follow_seen, self.follow_count = None, 0
        return True

    def _can_switch_quickly(self, index):
        return True

    def _reconsider(self):
        """Sonnet's controlled faster-switching experiment, restricted to branched kin."""
        if not self.SWITCH:
            return super()._reconsider()
        if len(self.worlds) == 1 or self._unsure():
            return super()._reconsider()
        here = self.acting
        if here is None or self._verified(self.worlds[here]) < MATURE:
            return super()._reconsider()
        options = [(self.fit[i], i) for i in range(len(self.worlds))
                   if i != here and not self.broken[i] and self._can_switch_quickly(i)
                   and (self.SWITCH_ALL or self._is_kin(here, i))]
        if options:
            value, other = max(options)
            if value > -0.01 and (self.broken[here] or value > self.fit[here] + QUICK):
                self._switch(other)
                return
        super()._reconsider()

    def _stores_acting_task(self, task):
        """Should the explaining kin memory keep this task without becoming home?"""
        home, other = self.home, self.acting
        if (not self.STORE_ACTING or self.searching is not None or other in (None, home)
                or not self._is_kin(home, other)):
            return False
        return (self.fit[other] > 0.0 and self.fit[other] > self.fit[home]
                and self._classify(other, task) not in BAD)

    def _stay_or_leave(self, task):
        self.finished_count += 1
        if self.SWITCH_LEAD:
            home = self.home
            for index in range(len(self.worlds)):
                if index != home and self._is_kin(home, index) and not self.broken[index]:
                    gain = self.fit[index] - self.fit[home]
                    if self.rival.get(index, 0.0) + gain >= LEAD:
                        self.rival[index] = RIVAL - gain
        if self._follows_task(task):
            left = self.home
            self.route_log.append(("follow", self.finished_count, left, self.acting, round(self.fit[left], 3),
                                   round(self.fit[self.acting], 3), self._classify(left, task),
                                   self._classify(self.acting, task)))
            copy_kind = self._classify(left, task)
            if (self.FOLLOW_COPY and self.fit[left] >= 0
                    and (not self.FOLLOW_COPY_CLEAN or copy_kind == "clean")):
                self.worlds[left] = self._learn_into(self.worlds[left], task)
                self.pend[left] = (self.pend[left] + [(task, "ambiguous")])[-MOST_PENDING:]
            self._leave(left)               # the existing leaving step: keep only what is established
            self._settle(self.acting, [task])
            self.events.append("follow")
            return
        if self._stores_acting_task(task):
            other = self.acting
            super()._stay_or_leave(task)
            if self.searching is None and self.home != other and other < len(self.worlds):
                self._add(other, task)
                self._establish(other)
                self.events.append("store")
            return
        super()._stay_or_leave(task)

    # ---- correction 2: reuse a kin memory that already explains a disputed stretch ---------
    def _stretch_tasks(self, index):
        """The pending disputed stretch `Branching._branch` would file, or None."""
        known = {}
        for key, mask in settled(self.core[index]):
            known[key] = known.get(key, 0) | mask
        pending = self.pend[index]
        first = next((i for i, (task, _) in enumerate(pending)
                      if any(key in known and not known[key] >> choice & 1
                             for key, choice in self._shown_by(task))), None)
        if first is None:
            return None
        return [task for task, kind in pending[first:] if kind not in UNFIT]

    def _explains(self, index, tasks):
        """The memory is not contradicted by the stretch, and enough of its settled choices held."""
        if any(self._classify(index, task) in BAD for task in tasks):
            return False
        tested = held = 0
        for task in tasks:
            for key, choice in self._shown_by(task):
                shown = single_answers(self.worlds[index], key)
                if shown:
                    tested += 1
                    held += (1 << choice) in shown
        return tested >= TESTED and held == tested

    def _explaining_kin(self, index, tasks):
        candidates = []
        for other in range(len(self.worlds)):
            if other != index and self._is_kin(index, other) and self._explains(other, tasks):
                candidates.append((self._verified(self.worlds[other]), other))
        return max(candidates)[1] if candidates else None

    def _reuse_branch(self, index):
        tasks = self._stretch_tasks(index)
        if not tasks:
            return False
        other = self._explaining_kin(index, tasks)
        if other is None:
            return False
        self._leave(index)
        self._settle(other, tasks)
        self.events.append("reuse")
        return True

    # ---- correction 3: consult kin established knowledge when the memory in use is silent ---
    def _consult_kin(self, dials, action):
        """An established kin choice for a target the acting memory has no settled answer for."""
        i = action[0]
        if self.acting is None or self.searching is not None:
            return action
        done = tuple(d == TOP for d in dials)
        if self.tried.get((i, dials[i], done), 0):
            return action
        targets = self.scene.targets
        key = dials[i], targets[i]
        if single_answers(self._memory(self.acting), key):
            return action
        others = sorted((k for k in range(len(self.worlds))
                         if self._is_kin(self.acting, k) and not self.broken[k]),
                        key=lambda k: -self._standing(k))
        for k in others:
            choice = unambiguous(self.core[k], key)
            if choice is not None:
                self.challenge = None
                return i, choice
        return action

    def choose(self, dials, locked=frozenset()):
        action = super().choose(dials, locked)
        if action is None or not self.CONSULT or self.frozen:
            return action
        return self._consult_kin(dials, action)


class Following(Routed):
    FOLLOW = True


class Reusing(Routed):
    REUSE = True


class Consulting(Routed):
    CONSULT = True


class Retaining(Routed):
    RETAIN = True


class FollowRetained(Routed):
    FOLLOW = True
    RETAIN = True


class Combined(Routed):
    FOLLOW = True
    REUSE = True
    CONSULT = True


class CombinedRetained(Routed):
    FOLLOW = True
    REUSE = True
    CONSULT = True
    RETAIN = True

class Quick(Routed):
    SWITCH = True


class QuickAll(Routed):
    SWITCH = True
    SWITCH_ALL = True


class Leading(Routed):
    SWITCH_LEAD = True


class Fast(Routed):
    SWITCH = True
    SWITCH_LEAD = True


class FollowRetainedFast(Routed):
    FOLLOW = True
    RETAIN = True
    SWITCH = True
    SWITCH_LEAD = True


class CombinedRetainedFast(Routed):
    FOLLOW = True
    REUSE = True
    CONSULT = True
    RETAIN = True
    SWITCH = True
    SWITCH_LEAD = True

class FastKin(Fast):
    ADOPT_KIN = True


class FollowRetainedFastKin(FollowRetainedFast):
    ADOPT_KIN = True

class FollowFast(Routed):
    FOLLOW = True
    SWITCH = True
    SWITCH_LEAD = True


class RetainFast(Routed):
    RETAIN = True
    SWITCH = True
    SWITCH_LEAD = True


class FollowFastKin(FollowFast):
    ADOPT_KIN = True


class RetainFastKin(RetainFast):
    ADOPT_KIN = True

class FollowingExact(Routed):
    FOLLOW = True
    FOLLOW_EXACT = True


class FollowRetainedFastExact(Routed):
    FOLLOW = True
    FOLLOW_EXACT = True
    RETAIN = True
    SWITCH = True
    SWITCH_LEAD = True

class GrowFast(Routed):
    RETAIN = True
    RETAIN_GROW = True
    SWITCH = True
    SWITCH_LEAD = True


class GrowFollowFastKin(Routed):
    FOLLOW = True
    RETAIN = True
    RETAIN_GROW = True
    SWITCH = True
    SWITCH_LEAD = True
    ADOPT_KIN = True

class FollowRetainedFastKinLead(Routed):
    FOLLOW = True
    FOLLOW_LEAD = True
    RETAIN = True
    SWITCH = True
    SWITCH_LEAD = True
    ADOPT_KIN = True

class OpenFollowRetainedFastKin(Routed):
    FOLLOW = True
    FOLLOW_SILENT = True
    RETAIN = True
    SWITCH = True
    SWITCH_LEAD = True
    ADOPT_KIN = True

class OpenCleanFollowRetainedFastKin(Routed):
    FOLLOW = True
    FOLLOW_EXACT = True
    FOLLOW_SILENT = True
    RETAIN = True
    SWITCH = True
    SWITCH_LEAD = True
    ADOPT_KIN = True

class OpenFollowRetainedFast(Routed):
    FOLLOW = True
    FOLLOW_SILENT = True
    RETAIN = True
    SWITCH = True
    SWITCH_LEAD = True


class StoreRetainedFast(Routed):
    STORE_ACTING = True
    RETAIN = True
    SWITCH = True
    SWITCH_LEAD = True


class StoreRetainedFastKin(StoreRetainedFast):
    ADOPT_KIN = True


class HybridRetainedFastKin(Routed):
    FOLLOW = True
    FOLLOW_SILENT = True
    FOLLOW_NEGATIVE = True
    STORE_ACTING = True
    RETAIN = True
    SWITCH = True
    SWITCH_LEAD = True
    ADOPT_KIN = True


class OpenFollowRetainedFastKinTurn(OpenFollowRetainedFastKin):
    FOLLOW_TURN = True


class OpenFollowRetainedFastKinQuick(OpenFollowRetainedFastKin):
    FOLLOW_QUICK = True


class OpenFollowRetainedFastKinAccum(OpenFollowRetainedFastKin):
    FOLLOW_ACCUM = True


class OpenTurnConsulting(OpenFollowRetainedFastKinTurn):
    CONSULT = True


class OpenTurnSafeRetained(OpenFollowRetainedFastKinTurn):
    RETAIN_AMBIGUOUS = False


class OpenTurnSafeStreak2(OpenTurnSafeRetained):
    FOLLOW_STREAK = 2


class OpenTurnSafeStreak3(OpenTurnSafeRetained):
    FOLLOW_STREAK = 3


class OpenTurnStrongStreak2(OpenTurnSafeStreak2):
    FOLLOW_STRONG = True


class OpenTurnCopied(OpenFollowRetainedFastKinTurn):
    FOLLOW_COPY = True


class OpenTurnHomeDisputed(OpenFollowRetainedFastKinTurn):
    FOLLOW_HOME_DISPUTED = True


class OpenTurnHomeLimit1(OpenFollowRetainedFastKinTurn):
    FOLLOW_HOME_LIMIT = 1.0


class OpenTurnHomeLimitHalf(OpenFollowRetainedFastKinTurn):
    FOLLOW_HOME_LIMIT = 0.5


class OpenTurnHomeLimitTurn(OpenFollowRetainedFastKinTurn):
    FOLLOW_HOME_LIMIT = TURN


class OpenTurnCopyClean(OpenTurnCopied):
    FOLLOW_COPY_CLEAN = True


class OpenTurnProtectYoung(OpenFollowRetainedFastKinTurn):
    FOLLOW_PROTECT_YOUNG = True


class OpenTurnNoCleanHome(OpenFollowRetainedFastKinTurn):
    FOLLOW_NO_CLEAN_HOME = True


class OpenTurnProtectYoungAll(OpenTurnNoCleanHome):
    FOLLOW_PROTECT_YOUNG_ALL = True


class OpenTurnNoCleanStreak3(OpenTurnNoCleanHome):
    FOLLOW_STREAK = 3


class OpenNoCleanAccum(OpenFollowRetainedFastKin):
    FOLLOW_NO_CLEAN_HOME = True
    FOLLOW_ACCUM = True


class OpenNoCleanWindow(OpenFollowRetainedFastKinTurn):
    FOLLOW_NO_CLEAN_HOME = True
    FOLLOW_WIN = 3
    FOLLOW_SPAN = 5


# Concise name for the evidence-backed development candidate.
Candidate = OpenTurnNoCleanHome
