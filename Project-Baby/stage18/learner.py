"""Stage XVIII learner: one memory per world, none labelled.

She is never told which world she is in. For every stored memory she keeps how much better it
predicts what her actions are doing than "a world never seen" would.

- Settled: she believes she is in one world. All she learns in a task goes into a working copy,
  which replaces that memory when the task ends without doubt. It is kept for good only after later
  tasks confirm she is still there.
- Searching: when evidence against that memory builds up (or an action proves it cannot describe
  this world), the memory is put back to its last confirmed state and no stored memory is written
  until she knows where she is. New knowledge goes to a scratch memory. She takes up an old memory
  once the evidence for it is clear, or keeps the scratch as a new world once none fits.
- Within any task, if another memory predicts the task better, she acts from it.

Where a world's rule is more than two conditions that must all hold, a third tier of explanations
is built (forms.py).

A new memory also entertains that its world's prerequisite and lock rules are ones she knows from
another world, weighed by how well each predicts its own proofs. Nothing is copied as fact.

With a single memory and no doubt she acts exactly as the Stage XVII learner.
"""
from itertools import combinations
from math import exp, log

from stage12.learner import TOP, TUPLES, Choices, pair_id
from stage15b.learner import CLEAR
from stage17.learner import Planning
from stage18.forms import Broad

HOLDS = 0.8        # chance a verified choice is still right if the world has not changed
                   # (a changed law alters up to half of them; a new world keeps one in four)
ALARM = 2.5        # accumulated evidence against the settled memory that starts a search
RIVAL = 6.0        # lead another memory builds over the settled one before she goes to it
TRUST_OLD = 3.0    # evidence for an old memory before she acts from it while searching
FOUND = 5.0        # evidence for an old memory that ends a search by taking it up
NOVEL = 5.0        # evidence against every old memory that ends a search with a new one
LEAD = 3.0         # and the lead over the next memory that taking one up needs
CONFIRM = 6.0      # evidence from later tasks needed before what she learned is kept for good
QUICK = 0.3        # outside learning, the lead another memory needs to be acted from
TURN = 1.5         # while learning, the lead needed to change memory inside a task
BACK = 12          # judged choices needed before going back to the world just left on them
PATIENCE = 12      # tasks after which a search is closed whatever the evidence
PLAUSIBLE = 3.0    # how far behind the best a memory may be and still be heeded
FEW = 8            # judged choices below which the memory just left is still used
JUDGED = 8         # verified choices judged before their share held means anything
KEPT = 0.55
RELATED = 0.45     # share held between this and KEPT leaves the question open for longer
LONG = 24          # judged choices at which an open question is settled        # share held at which a world is the same one with a changed law
MATURE = 40        # verified choices after which a memory can be ruled out
MAX_WORLDS = 6
FRESH_UNBLOCKED = 0.8
RATE = 0.1         # chance that a pair is a prerequisite under a rule she knows nothing about
VETTED = 16        # shared settled choices before two laws in one memory are compared
APART = 0.4        # share of them agreeing below which they are two worlds, not one changed law
CLEARLY = 0.9      # share of belief at which one known world stands out

KNOWLEDGE = ("relations", "locking", "contexts", "current", "tests", "streak", "record", "shared")


def unpair(pair):
    return TUPLES[pair // 64], TUPLES[pair % 64]


class Borrowing(Broad):
    """Prerequisite or lock knowledge for a world she is new to. Alongside her own explanations she
    entertains that the rule is one she already knows. A known rule is dropped as soon as one of
    her own facts contradicts it, and gains weight with each of her proofs it foresaw. Nothing
    borrowed is stored as fact."""
    def __init__(self, donors=()):
        super().__init__()
        self.donors = tuple(donors)
        self.said = [{} for _ in self.donors]      # donor chance per pair, remembered
        self.weighed = None
        self.follow = None     # while learning with no proof yet: the one known rule being tried
        self.turns = 0
        self.partner = None    # the same memory's other relation, with donors in the same order

    def __getstate__(self):
        return dict(super().__getstate__(), donors=self.donors, partner=self.partner,
                    turns=self.turns, follow=self.follow,
                    said=[{} for _ in self.donors], weighed=None)

    def _donor(self, index, pair):
        value = self.said[index].get(pair)
        if value is None:
            value = self.said[index][pair] = self.donors[index].probability(*unpair(pair))
        return value

    def foreseen(self, index):
        """How much better one known rule foresaw this relation's proofs than an unknown rule
        would, or None if one of her facts contradicts it."""
        if (any(self._donor(index, p) <= 0.5 for p in self.yes)
                or any(self._donor(index, p) > 0.5 for p in self.no)):
            return None
        total = sum(log(min(0.97, self._donor(index, p)) / RATE) for p in self.yes)
        # and of "at least one of these is needed", shown by a choice that later worked
        for group in self.some:
            held = min(0.97, max(0.01, max(self._donor(index, p) for p in group)))
            total += log(held / (1.0 - (1.0 - RATE) ** len(group)))
        return total

    def weights(self):
        """Share of belief on each known rule and, last, on a rule of its own. A world's
        prerequisites and locks travel together, so a known world that foresaw the other
        relation's proofs gains here too; failing there does not count against it here."""
        partner = self.partner
        stamp = (len(self.yes), len(self.no), len(self.some))
        if partner is not None:
            stamp += (len(partner.yes), len(partner.no), len(partner.some))
        if self.weighed is not None and self.weighed[0] == stamp:
            return self.weighed[1]
        scores = []
        for index in range(len(self.donors)):
            score = self.foreseen(index)
            if score is not None and partner is not None:
                score += max(0.0, partner.foreseen(index) or 0.0)
            scores.append(None if score is None else min(30.0, score))
        scores.append(0.0)
        top = max(v for v in scores if v is not None)
        share = [0.0 if v is None else exp(v - top) for v in scores]
        total = sum(share)
        self.weighed = stamp, [v / total for v in share]
        return self.weighed[1]

    def own(self, target, other):
        return super().probability(target, other)

    def probability(self, target, other):
        if target == other:
            return 0.0
        pair = pair_id(target, other)
        if pair in self.yes:
            return 1.0
        if pair in self.no:
            return 0.0
        own = super().probability(target, other)
        if not self.donors:
            return own
        share = self.weights()
        if not self.yes and not self.some and max(share[:-1]) < CLEARLY:
            # No proof yet and no known world stands out. Learning, she follows one known rule at
            # a time, so that a wrong one leads her to attempts that disprove it. Not learning,
            # she heeds them all.
            if self.follow is not None and share[self.follow]:
                return min(0.96, max(0.01, max(own, self._donor(self.follow, pair))))
            live = [self._donor(i, pair) for i in range(len(self.donors)) if share[i]]
            return min(0.96, max(0.01, max(live + [own])))
        mixed = share[-1] * own + sum(share[i] * self._donor(i, pair)
                                      for i in range(len(self.donors)) if share[i])
        return min(0.96, max(0.01, mixed))


def fork_relation(relation):
    """An independent copy that keeps the explanations already built. (`copy` would drop and
    rebuild them, which can give a different set from the same facts.)"""
    out = relation.__class__.__new__(relation.__class__)
    out.__dict__.update(relation.__dict__)
    out.no, out.yes, out.some = set(relation.no), set(relation.yes), list(relation.some)
    out.cache = dict(relation.cache)
    if isinstance(relation, Borrowing):
        out.said, out.weighed = [dict(d) for d in relation.said], relation.weighed
        out.follow = None
    return out


def partnered(memory):
    """Let a borrowing memory's two relations see each other's evidence about known worlds."""
    relations, locking = memory["relations"], memory["locking"]
    if isinstance(relations, Borrowing) and isinstance(locking, Borrowing) and relations.donors:
        relations.partner, locking.partner = locking, relations
    return memory


def fork_choices(choices):
    out = Choices()
    out.own, out.hints, out.table = dict(choices.own), dict(choices.hints), choices.table
    return out


def shared(one, other):
    """(keys on which both choice laws have settled, and agree; keys on which both have)."""
    same = total = 0
    for key, mask in one.own.items():
        theirs = other.own.get(key, 0)
        if theirs and not mask & (mask - 1) and not theirs & (theirs - 1):
            total += 1
            same += mask == theirs
    return same, total


def two_worlds(memory):
    """Does one memory hold two choice laws that cannot be one world's? A changed law keeps half
    its choices or more; another world's keeps about one in four."""
    for a, b in combinations(memory["contexts"], 2):
        same, total = shared(a, b)
        if total >= VETTED and same < APART * total:
            return True
    return False


def vetted(memory, confirmed):
    """May this state become the confirmed one? A law not confirmed before must first have been
    seen to agree with an earlier law of the same memory."""
    for index in range(len(confirmed["contexts"]), len(memory["contexts"])):
        if not any(total >= VETTED and same >= APART * total
                   for same, total in (shared(memory["contexts"][index], earlier)
                                       for earlier in memory["contexts"][:index])):
            return False
    return not two_worlds(memory)


def fork(memory):
    return partnered(dict(
        relations=fork_relation(memory["relations"]), locking=fork_relation(memory["locking"]),
        contexts=[fork_choices(c) for c in memory["contexts"]], current=memory["current"],
        tests=dict(memory["tests"]), streak=memory["streak"],
        record={k: list(v) for k, v in memory["record"].items()}, shared=memory["shared"]))


class Persisting(Planning):
    def __init__(self, arm="baby"):
        self.worlds = []                # stored memories (dicts of KNOWLEDGE)
        self.log = None
        self.searching = None           # while she does not know where she is: cum, tasks, scratch
        self.home = 0                   # the memory she believes describes where she is
        self.acting = 0                 # the memory in use (None: the scratch)
        self.identified = None          # only in an examination: the world a question showed
        super().__init__(arm)
        self.relations, self.locking = Broad(), Broad()
        self.worlds = [self._collect()]
        self.doubt = 0.0                # evidence against home, at most 0
        self.history = []               # [state of home after a task, evidence seen since]
        self.confirmed = None           # latest state of home that later evidence supported
        self.rival = {}                 # lead each other memory has built over home
        self.doubtful = []              # tasks since doubt was last nil
        self.events = []

    # ---- memories ----------------------------------------------------------------
    def _collect(self):
        return {name: getattr(self, name) for name in KNOWLEDGE}

    def _use(self, memory):
        for name in KNOWLEDGE:
            setattr(self, name, memory[name])

    def _new_memory(self):
        known = [w for w in self.worlds if w["relations"].yes or w["locking"].yes]
        return partnered(dict(
            relations=Borrowing([w["relations"] for w in known]),
            locking=Borrowing([w["locking"] for w in known]), contexts=[Choices()], current=0,
            tests={}, streak=0, record={k: [] for k in (0, 1, 2, 3, CLEAR)}, shared=None))

    def _memory(self, index):
        """The memory to act from. While searching, the one just left is used with what it had
        learned: in case the world is the same one after all."""
        if index is None:
            return self.searching["scratch"]
        if self.searching and self.searching["left"][0] == index:
            return self.searching["left"][1]
        return self.worlds[index]

    @staticmethod
    def _verified(memory):
        return sum(len(c.own) for c in memory["contexts"])

    def _judge(self, index):
        """What a memory is judged by. For the settled one, once enough of it is confirmed, never
        what is still unconfirmed, so that a new world cannot argue for itself."""
        if (self.searching is None and index == self.home and self.confirmed is not None
                and not self.frozen and self._verified(self.confirmed) >= MATURE):
            return self.confirmed
        return self.worlds[index]

    # ---- how well a memory predicts one action -------------------------------------
    def _predicts(self, index, memory, scene, before, action, advanced):
        """Evidence from one action: log P(outcome | this memory) - log P(outcome | a world never
        seen), and whether the outcome is impossible if the memory describes the world. A choice
        rule is judged once per task, when an action first reveals whether it holds: what she
        tries while looking for a new choice says nothing more."""
        i, choice = action
        step, attrs = before[i], scene.targets[i]
        relations = memory["relations"]
        unblocked, impossible = 1.0, False
        if step == 0:
            for j, other in enumerate(scene.targets):
                if j == i or before[j] == TOP:
                    continue
                pair = pair_id(attrs, other)
                if pair in relations.yes:
                    unblocked *= 0.02
                    impossible = impossible or advanced
                elif pair not in relations.no:      # the strongest suspicion, not their product:
                    unblocked = min(unblocked,      # many faint ones are not a belief
                                    1.0 - min(0.9, relations.probability(attrs, other)))
        value = 0.0
        if advanced and step == 0:
            value += min(0.0, log(max(0.01, unblocked) / FRESH_UNBLOCKED))
        elif self.frozen and step == 0 and unblocked <= 0.5:
            # a memory that expected this to be blocked foresaw the failure
            value += log((1 - 0.25 * unblocked) / (1 - 0.25 * FRESH_UNBLOCKED))
        key = step, attrs
        if (index, key) in self.judged:
            return value, impossible
        shown = {c.own[key] for c in memory["contexts"]
                 if key in c.own and not c.own[key] & (c.own[key] - 1)}
        if shown:
            expected = (1 << choice) in shown
            if advanced:
                value += log((HOLDS if expected else (1 - HOLDS) / 3) / 0.25)
            elif expected and unblocked > 0.5:
                value += log((1 - unblocked * HOLDS) / (1 - unblocked * 0.25))
            else:
                return value, impossible
        elif advanced:
            score = memory["contexts"][memory["current"]].scores(step, attrs)[choice]
            value += log((0.125 + 0.5 * min(HOLDS, score)) / 0.25)
        else:
            return value, impossible
        self.judged.add((index, key))
        if shown and index != "scratch":
            self.held[index][0] += (1 << choice) in shown and advanced
            self.held[index][1] += 1
        return value, impossible

    def _lock_conflict(self, memory, scene, finished, newly, spared):
        locking, targets = memory["locking"], scene.targets
        return (any(pair_id(targets[finished], targets[j]) in locking.no for j in newly)
                or any(pair_id(targets[finished], targets[j]) in locking.yes for j in spared))

    # ---- which memory is in use ----------------------------------------------------
    def _standing(self, index):
        carried = self.searching["cum"][index] if self.searching else 0.0
        return carried + self.fit[index]

    def _preferred(self):
        """While searching: an old memory the evidence favours, or the one just left while
        there is little to judge it by; else the scratch."""
        options = [(self._standing(i), i) for i in range(len(self.worlds))
                   if not self.broken[i]]
        value, index = max(options) if options else (0.0, None)
        if value > TRUST_OLD and value > self._scratch_standing():
            return index
        left = self.searching["left"][0]
        right, seen = self.searching["held"][left]
        seen += self.held[left][1]
        right += self.held[left][0]
        # outside learning, an unsure memory is not leaned on: what she has seen since is used
        if not self.frozen and not self.broken[left] and (seen < FEW or right >= RELATED * seen):
            return left
        return None

    def _scratch_standing(self):
        return self.searching["scratch_cum"] + self.scratch_fit

    def _take(self, index):
        """Act from a copy of this memory, so nothing is stored until the task is judged."""
        self.acting = index
        self._use(fork(self._memory(index)))
        self.settled = {}

    def start(self, scene):
        if scene is None or not self.worlds:
            super().start(scene)
            return
        self.fit = [0.0] * len(self.worlds)     # per memory, over this task
        self.broken = [False] * len(self.worlds)
        self.scratch_fit = 0.0                  # and for the scratch, while searching
        self.judged = set()                     # (memory, choice rule) already judged
        self.missed = False                     # an action has failed in this task
        self.held = [[0, 0] for _ in self.worlds]   # per memory: verified choices that held, judged
        self.task_scene = scene
        self.log = []
        if self.frozen and self.identified is not None:
            self._take(self.identified)
        else:
            self._take(self._preferred() if self.searching else self.home)
        self._turn(self._memory(self.acting))
        super().start(scene)

    def _unsure(self):
        """Does she not know which world she is in?"""
        return bool(self.searching) and not (self.frozen and self.identified is not None)

    def keep_context(self):
        """After an examination question: which stored memory it showed to describe this world.
        Nothing else is carried to the next question (see CLARIFICATION.md)."""
        known = self.identified
        if known is not None and self.broken[known]:
            known = None
        here = self.acting
        if here is not None and not self.broken[here] and self.fit[here] > 0:
            known = here
        return known

    def _others(self):
        """The other memories still plausible in this task."""
        best = max(self._standing(k) for k in range(len(self.worlds)))
        return [memory for k, memory in enumerate(self.worlds)
                if k != self.acting and not self.broken[k]
                and self._standing(k) >= best - PLAUSIBLE]

    def unanimous(self, pair):
        """Where only the third tier explains anything, its covers are what must agree."""
        relations = self.relations
        if (pair not in relations.yes and pair not in relations.no and relations.yes
                and not relations.simpler_alive()):
            covers = relations.third()
            if covers is not None:
                said = covers[:, pair]
                return bool(said.all() or not said.any())
        return super().unanimous(pair)

    def _disputed(self, pair):
        """A borrowed belief that her own explanations do not share is one to test."""
        relations = self.relations
        if (isinstance(relations, Borrowing) and relations.donors and pair not in relations.yes
                and pair not in relations.no):
            target, other = unpair(pair)
            if (relations.probability(target, other) > 0.5) != (relations.own(target, other) > 0.5):
                return True
        return super()._disputed(pair)

    def _needs(self, i, j):
        """While she does not know which world she is in, once an action has failed, a
        prerequisite believed by any plausible memory counts."""
        chance = super()._needs(i, j)
        if self.log is None or len(self.worlds) == 1 or not self.missed or not self._unsure():
            return chance
        targets = self.scene.targets
        for memory in self._others():
            chance = max(chance, memory["relations"].probability(targets[i], targets[j]))
        return chance

    def choose(self, dials, locked=frozenset()):
        """With other memories still plausible, begin with a needed target that none of them
        thinks is blocked. Only the order changes, never what is to be done."""
        action = super().choose(dials, locked)
        if action is None or len(self.worlds) == 1:
            return action
        if not self.frozen:         # in an examination, spare actions are too few to spend so
            action = self._try_elsewhere(dials, action)
        others = self._others()
        targets = self.scene.targets

        def blocked(i):
            return dials[i] == 0 and any(
                memory["relations"].probability(targets[i], targets[j]) > 0.5
                for memory in others for j in range(len(dials)) if j != i and dials[j] < TOP)

        if not others or not blocked(action[0]):
            return action
        done = tuple(d == TOP for d in dials)
        for goal in self.scene.goals:
            need, first, impossible = self.plan(dials, goal)
            if impossible or action[0] not in need:
                continue
            for i in sorted(need):
                if (dials[i] < TOP and i not in locked and not blocked(i)
                        and not self.tried.get((i, dials[i], done), 0)
                        and all(dials[j] == TOP for j in first.get(i, ()))
                        and all(self._needs(i, j) <= 0.5 for j in range(len(dials))
                                if j != i and dials[j] < TOP)):
                    scores = self.contexts[self.current].scores(dials[i], targets[i])
                    self.challenge = None
                    return i, max(range(4), key=scores.__getitem__)
        return action

    def _try_elsewhere(self, dials, action):
        """Something has just failed on this target: before guessing, do what another memory
        would do about it (its prerequisite first, then the choice it has seen work). It may be
        that she is in that world. Only this action changes; nothing is stored."""
        i = action[0]
        done = tuple(d == TOP for d in dials)
        if not self.tried.get((i, dials[i], done), 0):
            return action
        if self.challenge is not None and self.challenge[0] == i:
            return action
        targets = self.scene.targets
        others = sorted((k for k in range(len(self.worlds))
                         if k != self.acting and not self.broken[k]),
                        key=lambda k: -self._standing(k))
        for k in others:
            memory = self.worlds[k]
            t, path = i, {i}
            while dials[t] == 0:                     # what that memory says must come first
                chance, j = max(((memory["relations"].probability(targets[t], targets[j]), j)
                                 for j in range(len(dials))
                                 if j != t and j not in path and dials[j] < TOP), default=(0, 0))
                if chance <= 0.5 or j in self.locked:
                    break
                t = j
                path.add(j)
            failed = self.tried.get((t, dials[t], done), 0)
            key = dials[t], targets[t]
            for context in [memory["contexts"][memory["current"]]] + memory["contexts"]:
                mask = context.own.get(key, 0)
                if mask and not mask & (mask - 1) and not failed & mask:
                    self.challenge = None
                    return t, mask.bit_length() - 1
        return action

    def _turn(self, stored):
        """Pick which borrowed rule this task follows."""
        relations = self.relations
        if not isinstance(relations, Borrowing) or not relations.donors:
            return
        relations.follow = None
        if self.frozen or relations.yes or relations.some:
            return
        share = relations.weights()
        live = [i for i in range(len(relations.donors)) if share[i]]
        if live:
            stored["relations"].turns += 1
            relations.follow = live[stored["relations"].turns % len(live)]
        relations.cache = {}

    def _refutes(self, memory, before, action, advanced):
        """Does this outcome show the memory's own facts cannot be facts about this world? Pure
        logic, so it never happens while the memory describes the world she is in:
        - a choice that failed now works, and every target finished in between is one it has as
          proven not to be needed;
        - a memory still too young to be judged by its predictions has a choice it has seen work
          contradicted (a law is not taken to change before the world has been learned)."""
        if not advanced or self.frozen:
            return False
        i, choice = action
        step, attrs = before[i], self.scene.targets[i]
        if self._verified(memory) < MATURE:
            shown = {c.own[step, attrs] for c in memory["contexts"] if (step, attrs) in c.own}
            single = {m for m in shown if not m & (m - 1)}
            if single and (1 << choice) not in single:
                return True
        if step:
            return False
        now = {pair_id(attrs, other) for j, other in enumerate(self.scene.targets)
               if j != i and before[j] < TOP}
        no = memory["relations"].no
        return any(earlier - now <= no for earlier in self.failures.get((i, step, choice), []))

    def observe(self, before, action, advanced):
        self.missed |= not advanced
        for index in range(len(self.worlds)):
            memory = self._judge(index)
            value, impossible = self._predicts(index, memory, self.scene, before, action, advanced)
            self.fit[index] += value
            self.broken[index] |= impossible or self._refutes(memory, before, action, advanced)
        if self.searching:
            self.scratch_fit += self._predicts("scratch", self.searching["scratch"],
                                               self.scene, before, action, advanced)[0]
        self.log.append(("act", before, action, advanced, self.challenge, self.scene.goals))
        super().observe(before, action, advanced)
        self._reconsider()

    def see_locks(self, finished, newly, spared):
        for index in range(len(self.worlds)):
            self.broken[index] |= self._lock_conflict(self._judge(index), self.scene, finished,
                                                      newly, spared)
        self.log.append(("locks", finished, newly, spared))
        super().see_locks(finished, newly, spared)
        self._reconsider()

    def _reconsider(self):
        """Inside a task: act from the memory that predicts it best."""
        if len(self.worlds) == 1:
            return
        if self._unsure():
            wanted = self._preferred()
        else:
            here = self.acting
            options = [(self.fit[i], i) for i in range(len(self.worlds))
                       if i != here and not self.broken[i]]
            if not options:
                return
            value, other = max(options)
            young = self._verified(self.worlds[here]) < MATURE
            # Quickly outside learning, or, for a world's first doubts, when two things have
            # gone against the memory in use and nothing for it. Otherwise another memory must
            # have something to show for itself.
            quickly = not young and (self.frozen or (not self.held[here][0]
                                                      and self.fit[here] < -2.0))
            lead, floor = (QUICK, -0.01) if quickly else (TURN, 0.0)
            if not (value > floor and (self.broken[here] or value > self.fit[here] + lead)):
                return
            wanted = other
        if wanted != self.acting:
            self._switch(wanted)

    def _switch(self, index):
        """Act from another memory for the rest of the task, replaying the task so far into it."""
        tried, locked = dict(self.tried), self.locked
        self.acting = index
        self._use(fork(self._memory(index)))
        self._replay(self.task_scene, self.log)
        self.tried, self.locked = tried, locked
        self.settled = {}

    def _replay(self, scene, entries):
        """Apply a task's actions to whatever memory is in use."""
        Planning.start(self, scene)
        for entry in entries:
            if entry[0] == "act":
                _, before, action, advanced, challenge, goals = entry
                self.scene = type(scene)(scene.targets, goals)
                self.challenge = challenge
                Planning.observe(self, before, action, advanced)
            else:
                Planning.see_locks(self, *entry[1:])

    def _learn_into(self, memory, task):
        """A copy of `memory` that has also learned this task."""
        scene, entries, level, solved, size = task
        self._use(fork(memory))
        self._replay(scene, entries)
        Planning.finish(self, level, solved, size)
        return self._collect()

    # ---- after a task -----------------------------------------------------------------
    def finish(self, level, solved, size):
        super().finish(level, solved, size)
        task = self.task_scene, self.log, level, solved, size
        if self.searching:
            for i, (right, seen) in enumerate(self.held[:len(self.searching["held"])]):
                self.searching["held"][i][0] += right
                self.searching["held"][i][1] += seen
            self._search_on(task)
        else:
            self._stay_or_leave(task)
        # between tasks the attributes show the memory she would use next
        self._use(self.worlds[self.home] if self.searching is None
                  else self.searching["scratch"])

    @staticmethod
    def _clash(one, other):
        """Do proofs held by one memory contradict proofs held by another?"""
        return any(one[k].yes & other[k].no or one[k].no & other[k].yes
                   for k in ("relations", "locking"))

    def _stay_or_leave(self, task):
        home = self.home
        value = self.fit[home]
        # A young memory's failures are mostly what it has yet to learn, so they raise no doubt:
        # it is left only on a contradiction (see _refutes) or for a memory clearly better.
        young = self._verified(self.worlds[home]) < MATURE
        self.doubt = min(0.0, self.doubt + value)
        if self.acting == home and self._clash(self._collect(), self.worlds[home]):
            self.broken[home] = True
        # another memory has been explaining things clearly better: go straight there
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
            # the earlier tasks that raised the doubt belong to wherever she is now
            for earlier, fit in earlier_doubts:
                search["tasks"].append(earlier)
                for i, v in enumerate(fit):
                    search["cum"][i] += v
                search["scratch"] = self._learn_into(search["scratch"], earlier)
            self._search_on(task)
            return
        # still here
        if young:
            self.doubt = 0.0
        if self.doubt == 0.0:
            self.doubtful = []
        else:
            self.doubtful.append((task, list(self.fit)))
        if self.confirmed is None:
            self.confirmed = fork(self.worlds[home])
        # She is still here. A task acted from another memory is still learned by the settled one
        # if that one explains it too, or is too new to be judged by.
        if self.acting == home:
            self.worlds[home] = self._collect()
        elif value >= 0 or self._verified(self.worlds[home]) < MATURE:
            self.worlds[home] = self._learn_into(self.worlds[home], task)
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
        """Put the settled memory back to its last confirmed state."""
        if self.confirmed is not None:
            self.worlds[self.home] = fork(self.confirmed)
        self.history, self.doubt, self.rival, self.doubtful = [], 0.0, {}, []

    def _settle(self, index, tasks):
        left = self.searching.get("left") if self.searching else None
        self.home, self.searching = index, None
        self.confirmed = fork(self.worlds[index])
        if left and left[0] == index:       # a false alarm: nothing she had learned there is lost
            self.worlds[index], tasks = left[1], []
            self.events.append("false alarm")
        for task in tasks:
            self.worlds[index] = self._learn_into(self.worlds[index], task)
        self.history, self.doubt = [[fork(self.worlds[index]), 0.0]], 0.0
        self.rival, self.doubtful = {}, []
        self.events.append("settle")

    def _search_on(self, task):
        search = self.searching
        search["tasks"].append(task)
        for i in range(len(self.worlds)):
            search["cum"][i] += self.fit[i]
        search["scratch_cum"] += self.scratch_fit
        search["scratch"] = self._learn_into(search["scratch"], task)
        # the world just left goes on learning too, on the side, in case it is still this one
        search["left"][1] = self._learn_into(search["left"][1], task)
        for i, memory in enumerate(self.worlds):       # a contradiction rules a memory out
            if self.broken[i] or self._clash(search["scratch"], memory):
                search["cum"][i] = -1000.0
        ranked = sorted(((v, i) for i, v in enumerate(search["cum"])), reverse=True)
        best, index = ranked[0]
        second = ranked[1][0] if len(ranked) > 1 else -NOVEL
        mine, count = search["scratch_cum"], len(search["tasks"])
        if best >= FOUND and best >= second + LEAD and best >= mine + LEAD:
            self._settle(index, search["tasks"])       # an old world, clearly
            return
        ruled_out = all(v <= -NOVEL or (v <= 0 and self._verified(self.worlds[i]) < MATURE)
                        for v, i in ranked)
        # Only the world she was in can have had its law changed. It keeps half its choices or
        # more; another world keeps about one in four. Between the two the question stays open.
        home = search["left"][0]
        right, judged = search["held"][home]
        alive = search["cum"][home] > -1000.0
        if alive and judged >= BACK and right >= KEPT * judged:
            self._settle(home, search["tasks"])
            return
        if alive and RELATED * judged <= right and judged < LONG and count < PATIENCE:
            return
        if alive and judged >= LONG and right >= RELATED * judged:
            self._settle(home, search["tasks"])
        elif (count >= 2 and (not alive or judged >= JUDGED)
              and (ruled_out or mine >= max(best, 0.0) + NOVEL)):
            self._adopt(search["scratch"])
        elif count >= PATIENCE:
            if best > max(mine, 0.0):
                self._settle(index, search["tasks"])
            else:
                self._adopt(search["scratch"])

    def _adopt(self, scratch):
        """The scratch memory is a new world."""
        self.searching = None
        self.worlds.append(scratch)
        if len(self.worlds) > MAX_WORLDS:
            del self.worlds[min(range(len(self.worlds) - 1),
                                key=lambda i: self._verified(self.worlds[i]))]
            self.events.append("forgot")
        self.home = len(self.worlds) - 1
        self.confirmed = None
        self.history, self.doubt, self.rival, self.doubtful = [], 0.0, {}, []
        self.events.append("new")
