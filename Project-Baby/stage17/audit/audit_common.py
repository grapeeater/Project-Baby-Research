"""Audit physics and drivers, written for the audit. Nothing here imports stage17.world or the
study's Episode classes. The hidden rules (right / requires / locks) are called directly."""
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).resolve().parent))
TOP = 2
TUP = list(product(range(4), repeat=3))


def lk(rules, a, b):
    f = getattr(rules, "locks", None)
    return bool(f and a != b and f(a, b))


def closure(rules, T, goal):
    need, stack = {goal}, [goal]
    while stack:
        i = stack.pop()
        for j in range(len(T)):
            if j != i and j not in need and rules.requires(T[i], T[j]):
                need.add(j); stack.append(j)
    return need


def reach_states(rules, T, need):
    """All sets of completed needed targets reachable by legal completions (own search)."""
    need = sorted(need); start = frozenset(); seen = {start}; stack = [start]
    while stack:
        S = stack.pop()
        for a in need:
            if a in S: continue
            if any(b not in S for b in need if b != a and rules.requires(T[a], T[b])): continue
            if any(lk(rules, T[i], T[a]) for i in S): continue          # a was locked when i completed
            N = S | {a}
            if N not in seen: seen.add(N); stack.append(N)
    return seen


def feasible(rules, T, goal):
    need = closure(rules, T, goal)
    return frozenset(need) in reach_states(rules, T, need)


def dead_end_reachable(rules, T, goal):
    """Is there a legal sequence of completions of needed targets after which the goal is lost?"""
    need = closure(rules, T, goal); states = reach_states(rules, T, need); full = frozenset(need)
    if full not in states: return None
    good = {full}; changed = True
    while changed:                                # states from which full is still reachable
        changed = False
        for S in states:
            if S in good: continue
            for a in need:
                if a not in S and (S | {a}) in good and (S | {a}) in states \
                        and not any(b not in S for b in need if b != a and rules.requires(T[a], T[b])) \
                        and not any(lk(rules, T[i], T[a]) for i in S):
                    good.add(S); changed = True; break
    return any(S not in good for S in states)


def shortest(rules, T, goals):
    sizes = [len(closure(rules, T, g)) for g in goals if feasible(rules, T, g)]
    return TOP * min(sizes) if sizes else None


class World:
    def __init__(self, rules, T, changed=False):
        self.r, self.T, self.ch = rules, T, changed
        self.d = [0] * len(T); self.locked = set()

    def step(self, i, c):
        T, d = self.T, self.d
        blocked = any(j != i and d[j] < TOP and self.r.requires(T[i], T[j]) for j in range(len(T)))
        ok = d[i] < TOP and i not in self.locked and not blocked and c == self.r.right(self.ch, d[i], T[i])
        newly, spared = set(), set()
        if ok:
            d[i] += 1
            if d[i] == TOP:
                for j in range(len(T)):
                    if j != i and d[j] < TOP and j not in self.locked:
                        (newly if lk(self.r, T[i], T[j]) else spared).add(j)
                self.locked |= newly
        return ok, newly, spared


def drive(learner, rules, scene, changed, limit, view=None, sighted=True, check=None, hook=None):
    """Run one episode on audit physics. limit=0: shortest + 2. Returns dict like the study's."""
    learner.start(view or scene)
    w = World(rules, scene.targets, changed); best = shortest(rules, scene.targets, scene.goals)
    log = []; bad = 0
    for _ in range(limit or best + 2):
        before = tuple(w.d)
        act = learner.choose(before, frozenset(w.locked)) if sighted else learner.choose(before)
        if act is None: break
        ok, newly, spared = w.step(*act)
        learner.observe(before, act, ok)
        if sighted and (newly or spared): learner.see_locks(act[0], newly, spared)
        log.append((act[0], act[1], int(ok)))
        if not learner.frozen:
            bad += sum(not mask >> rules.right(changed, s, a) & 1 for s, a, mask in learner.written)
        if hook: hook(w)
        if any(w.d[g] == TOP for g in scene.goals): break
    solved = any(w.d[g] == TOP for g in scene.goals)
    return dict(success=solved and len(log) <= best + 2, solved=solved, shortest=best, used=len(log), log=log,
                false_rules=bad, dials=list(w.d), locked=set(w.locked))


def bad_relation(truth, rel):
    """Stored facts in a relation that are untrue. truth(t, u) -> bool on attribute tuples."""
    def real(p): return TUP[p // 64] != TUP[p % 64] and truth(TUP[p // 64], TUP[p % 64])
    return sum(real(p) for p in rel.no) + sum(not real(p) for p in rel.yes) + sum(not any(real(p) for p in g) for g in rel.some)


def bad_choices(rules, learner, laws=(False, True)):
    """Verified single choices in any memory that match neither law (a memory may hold either law)."""
    bad = 0
    for mem in learner.contexts:
        for (step, attrs), mask in mem.own.items():
            if mask and not mask & (mask - 1):
                c = mask.bit_length() - 1
                bad += not any(rules.right(l, step, attrs) == c for l in laws)
    return bad


def wrong_beliefs(truth, rel):
    fp = miss = 0
    for t in TUP:
        for u in TUP:
            if t != u:
                b = rel.probability(t, u) > 0.5; r = bool(truth(t, u)); fp += b and not r; miss += r and not b
    return fp, miss
