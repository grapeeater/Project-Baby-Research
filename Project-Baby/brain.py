"""A learner and three planners operating exclusively on the public interface.

The binary register is persistent within an episode. In this first finite
experiment a reader is either silent or reveals the register faithfully.
Which badge has which behavior and which outputs satisfy a caller are learned.
"""

from collections import OrderedDict, deque
from dataclasses import dataclass

from common import State, advance, legal


MARKS = ("?", "0", "1")
MIN_EVIDENCE = 2


@dataclass
class Row:
    value: str
    count: int


class Model:
    def __init__(self, exact=False):
        self.exact = exact
        self.sensors = {}
        self.outputs = {}
        self.blank_failures = set()
        self.versions = {}
        self.witnesses = deque(maxlen=96)
        self.observations = 0
        self.revisions = 0

    def sensor(self, badge):
        row = self.sensors.get(badge)
        return row.value if row and row.count >= MIN_EVIDENCE else "unknown"

    def sensor_version(self, badge):
        return self.versions.get(badge, 0)

    def output_masks(self, goal):
        masks = []
        for mark in ("0", "1"):
            mask = 0
            for index, action in enumerate(("out0", "out1")):
                row = self.outputs.get((goal, mark, action))
                if row and row.count >= MIN_EVIDENCE and row.value == "pass":
                    mask |= 1 << index
            masks.append(mask)
        unobserved = masks[0] & masks[1]
        for index, action in enumerate(("out0", "out1")):
            if (goal, action) in self.blank_failures:
                unobserved &= ~(1 << index)
        return (unobserved, *masks)

    def set_sensor(self, badge, counts):
        """Evaluator injection, solely for the supplied-model control."""
        if not self.exact:
            raise ValueError("supplied laws require Model(exact=True)")
        support = {key for key, count in counts.items() if count > 0}
        if support == {"0", "1"}:
            kind = "live"
        elif support == {"-"}:
            kind = "silent"
        else:
            raise ValueError(f"outside deterministic reader scope: {support}")
        self.sensors[badge] = Row(kind, max(MIN_EVIDENCE, sum(counts.values())))
        self.versions[badge] = self.sensor_version(badge) + 1

    def set_output(self, goal, mark, action, success):
        if not self.exact:
            raise ValueError("supplied laws require Model(exact=True)")
        if mark == "?":
            if success:
                self.blank_failures.discard((goal, action))
            else:
                self.blank_failures.add((goal, action))
        else:
            self.outputs[goal, mark, action] = Row("pass" if success else "fail", MIN_EVIDENCE)

    def _record(self, table, key, value, label):
        old = table.get(key)
        events = []
        if old is None or old.value != value:
            if old is not None:
                self.revisions += 1
                events.append(f"{label} contradicted: {old.value} -> {value}; rechecking")
            table[key] = Row(value, 1)
        else:
            old.count += 1
            if old.count == MIN_EVIDENCE:
                events.append(f"{label} supported: {value} ({MIN_EVIDENCE} observations)")
        return events

    def observe(self, board, goal, state, action, emitted=None, success=None):
        if self.exact:
            raise ValueError("supplied model is frozen")
        self.observations += 1
        events = []
        if action == "read":
            if emitted not in ("-", "0", "1"):
                raise ValueError("read needs the observed emission")
            badge = board.nodes[state.node].badge
            before = self.sensor(badge)
            kind = "silent" if emitted == "-" else "live"
            events = self._record(self.sensors, badge, kind, f"reader {badge}")
            if self.sensor(badge) != before:
                self.versions[badge] = self.sensor_version(badge) + 1
        elif action in ("out0", "out1"):
            if success is None:
                raise ValueError("commitment needs binary feedback")
            if state.mark == "?":
                if not success and (goal, action) not in self.blank_failures:
                    self.blank_failures.add((goal, action))
                    events.append(f"{goal} {action} failed without a reading")
            else:
                key = goal, state.mark, action
                events = self._record(self.outputs, key, "pass" if success else "fail",
                                      f"{goal} observed {state.mark} {action}")
        if events:
            # Keep actual triggering observations as bounded recovery evidence.
            self.witnesses.append((self.observations, goal, state, action, emitted, success, tuple(events)))
        return events


@dataclass(frozen=True)
class Policy:
    action: str
    cost: float
    steps: float
    children: tuple = ()  # (observable branch name, contingent continuation)
    opportunity: str | None = None


@dataclass(frozen=True)
class Entry:
    policy: Policy | None
    deps: tuple
    caller: str


class SearchLimit(Exception):
    pass


class Planner:
    """Robust, then minimum expected fee, then minimum expected duration.

    The ordinary cache retains a complete contingent policy with bound output
    actions. Baby exports the same tree up to caller-dependent bindings. At a
    leaf, a binding is available only if some single action is feasible in the
    whole current belief. A feasibility bit for '?' is computed separately
    from the two singletons to preserve this condition.
    """

    def __init__(self, mode, model, max_entries=192, max_expansions=10000):
        if mode not in ("baby", "cache", "fresh"):
            raise ValueError(f"unknown planner mode {mode}")
        self.mode = mode
        self.model = model
        self.max_entries = max_entries
        self.max_expansions = max_expansions
        self.cache = OrderedDict()

    def decide(self, board, goal, state):
        masks = self.model.output_masks(goal)
        signature = tuple(bool(m) for m in masks) if self.mode == "baby" else masks
        # Even fresh search may memoize dynamic-programming subproblems within
        # a decision. Its workspace is discarded at the end of that decision.
        cache = OrderedDict() if self.mode == "fresh" else self.cache
        counts = {"expansions": 0, "hits": 0, "cross_caller_hits": 0,
                  "dependency_checks": 0, "evictions": 0, "invalidations": 0}

        def visit(current):
            key = (board, current, signature)
            cached = cache.get(key)
            if cached is not None:
                valid = True
                for badge, version in cached.deps:
                    counts["dependency_checks"] += 1
                    if self.model.sensor_version(badge) != version:
                        valid = False
                        break
                if valid:
                    cache.move_to_end(key)
                    counts["hits"] += 1
                    counts["cross_caller_hits"] += int(cached.caller != goal)
                    return cached
                del cache[key]
                counts["invalidations"] += 1

            if counts["expansions"] >= self.max_expansions:
                raise SearchLimit
            counts["expansions"] += 1
            node = board.nodes[current.node]
            actions = legal(board, current)
            mask = masks[MARKS.index(current.mark)]
            best = None
            dependencies = {}

            def consider(policy):
                nonlocal best
                if best is None or (policy.cost, policy.steps) < (best.cost, best.steps):
                    best = policy

            if actions and node.terminal and mask:
                # Zero fee and one action is a lower bound for any solution.
                bound = "out0" if mask & 1 else "out1"
                best = Policy("bind" if self.mode == "baby" else bound, 0.0, 1.0)
            elif current.remaining > 1:
                for action in actions:
                    if action.startswith("go"):
                        child = visit(advance(board, current, action))
                        dependencies.update(child.deps)
                        plan = child.policy
                        if plan is not None:
                            consider(Policy(action, plan.cost, 1 + plan.steps,
                                            (("move", plan),), plan.opportunity))
                if "read" in actions and current.mark == "?":
                    # A known register cannot change within this finite tier.
                    # A silent read consumes resources and preserves the belief.
                    badge = node.badge
                    dependencies[badge] = self.model.sensor_version(badge)
                    if self.model.sensor(badge) == "live":
                        children = []
                        for mark in ("0", "1"):
                            child = visit(advance(board, current, "read", mark))
                            dependencies.update(child.deps)
                            children.append((mark, child.policy))
                        if all(p is not None for _, p in children):
                            fee = node.price + sum(p.cost for _, p in children) / 2
                            duration = 1 + sum(p.steps for _, p in children) / 2
                            consider(Policy("read", fee, duration, tuple(children), badge))
            # Include failed and costlier alternatives. A previously unusable
            # reader can become cheaper than the stored winning continuation.
            result = Entry(best, tuple(sorted(dependencies.items())), goal)
            if self.max_entries:
                cache[key] = result
                if len(cache) > self.max_entries:
                    cache.popitem(last=False)
                    counts["evictions"] += 1
            return result

        try:
            entry = visit(state)
            plan = entry.policy
            status = ("exact feasible" if self.model.exact else "empirically supported") if plan else (
                "infeasible" if self.model.exact else "no supported continuation")
        except SearchLimit:
            entry = None
            plan = None
            status = "search limit; unknown"
        action = plan.action if plan else "abstain"
        if action == "bind":
            action = "out0" if masks[MARKS.index(state.mark)] & 1 else "out1"
        reason = {
            "status": status,
            "feasible": plan is not None,
            "estimated_probe_cost": plan.cost if plan else None,
            "estimated_steps": plan.steps if plan else None,
            "opportunity": plan.opportunity if plan else None,
            "dependencies": dict(entry.deps) if entry else {},
            "terminal_masks": dict(zip(MARKS, masks)),
            **counts,
        }
        return action, reason
