"""Privileged finite checker. It does not call the agent, common.advance/legal,
or worlds.transition. It enumerates observation-compatible sets of trajectories.
"""
from functools import lru_cache
from math import inf


def shared_outputs(allowed):
    """Intersection over all worlds. Pairwise compatibility is insufficient."""
    rows = iter(allowed)
    return frozenset(next(rows)).intersection(*rows)


def _acceptable(rules, goal, bit):
    mode = rules.modes[goal]
    if mode == "any":
        return ("out0", "out1")
    if mode == "direct":
        return ("out0",) if bit == 0 else ("out1",)
    if mode == "inverse":
        return ("out1",) if bit == 0 else ("out0",)
    raise ValueError(f"Unknown target interpretation {mode}")


def solve(rules, board, goal, state, bits=(0, 1)):
    """Return feasibility, minimum expected fee and ALL optimal first moves.

    The task requires success for every world. Fees average over a uniform
    prior conditional on the current reports. The final commitment costs a tick.
    An infeasible task has infinite feasible fee and an empty action tuple.
    """
    worlds = tuple(sorted(set(bits)))
    if state.mark != "?":
        worlds = tuple(b for b in worlds if str(b) == state.mark)
    if not worlds or not set(worlds) <= {0, 1}:
        raise ValueError("Empty or invalid initial support")

    @lru_cache(None)
    def enumerate_policies(site, ticks, already_read, compatible):
        if ticks == 0:
            return False, inf, ()
        node = board.nodes[site]
        prices = {}
        if node.terminal:
            for act in shared_outputs(_acceptable(rules, goal, b) for b in compatible):
                prices[act] = 0.0
        for i, dest in enumerate(node.edges):
            feasible, fee, _ = enumerate_policies(dest, ticks-1, False, compatible)
            if feasible:
                prices[f"go{i}"] = fee
        if not already_read:
            branches = {}
            for b in compatible:
                report = str(b) if node.badge in rules.live_readers else "-"
                branches.setdefault(report, []).append(b)
            total = node.price
            for members in branches.values():
                feasible, fee, _ = enumerate_policies(site, ticks-1, True, tuple(members))
                if not feasible:
                    break
                total += len(members) / len(compatible) * fee
            else:
                prices["read"] = total
        if not prices:
            return False, inf, ()
        minimum = min(prices.values())
        return True, minimum, tuple(sorted(k for k,v in prices.items() if v == minimum))

    if state.remaining < 0:
        raise ValueError("Negative clock")
    return enumerate_policies(state.node, state.remaining, state.used, worlds)


def oracle_model(rules):
    """Construct an exact model exclusively for the supplied-model arm."""
    from brain import Model
    model = Model(exact=True)
    for badge in rules.badges:
        model.set_sensor(badge, {"0": 1, "1": 1} if badge in rules.live_readers else {"-": 2})
    for goal in rules.goals:
        rows = [_acceptable(rules, goal, b) for b in (0, 1)]
        for action in ("out0", "out1"):
            model.set_output(goal, "?", action, all(action in row for row in rows))
            for bit, row in enumerate(rows):
                model.set_output(goal, str(bit), action, action in row)
    return model
