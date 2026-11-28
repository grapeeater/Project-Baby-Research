"""Exhaustive evaluator. This module is never imported by a learner."""
from collections import Counter, defaultdict
from itertools import combinations
from math import isclose

from brain import Model, Planner
from common import State
from reference import oracle_model, shared_outputs, solve
from worlds import Rules, boards, episode_stepper, transition


def _moves(board, state):
    node = board.nodes[state.node]
    moves = ["abstain"]
    if not state.used:
        moves.append("read")
    moves.extend(f"go{i}" for i in range(len(node.edges)))
    if node.terminal:
        moves.extend(("out0", "out1"))
    return moves


def _expected_step(rules, board, goal, state, action, bit):
    """Independent concrete transition using the finite-tier specification."""
    node = board.nodes[state.node]
    ticks = state.remaining - 1
    target, mark, used = state.node, state.mark, state.used
    report, success = None, None
    done = action == "abstain" or action.startswith("out") or ticks == 0
    if action == "read":
        report = str(bit) if node.badge in rules.live_readers else "-"
        if report != "-":
            mark = report
        used = True
    elif action.startswith("go"):
        target, used = node.edges[int(action[2:])], False
    if action.startswith("out"):
        orientation = rules.modes[goal]
        required = {"direct": bit, "inverse": 1 - bit}
        success = orientation == "any" or int(action[-1]) == required[orientation]
    elif ticks == 0 and action != "abstain":
        success = False
    return State(target, ticks, mark, used), report, done, success


def adverse_fixtures():
    # The exact model can only express individually noiseless reader types.
    model = Model(exact=True)
    try:
        model.set_sensor("unreliable", {"0": 1, "1": 1, "-": 1})
    except ValueError:
        noisy_rejected = True
    else:
        raise AssertionError("unsupported mixed live/silent reader accepted as exact")

    # A hidden flip occurs after a reading; the final public history is equal
    # with or without the flip. Enumerate both allocations for each reading.
    ambiguous = 0
    for prior_reading in (0, 1):
        allowed = [{f"out{prior_reading}"}, {f"out{1-prior_reading}"}]
        if shared_outputs(allowed):
            raise AssertionError("indistinguishable flip has no robust commitment")
        ambiguous += 1
    sets = [{"a", "b"}, {"b", "c"}, {"a", "c"}]
    if not all(left & right for left, right in combinations(sets, 2)) or shared_outputs(sets):
        raise AssertionError("three-world joint-support trap")
    return {"mixed_support_rejected": noisy_rejected, "unobservable_flip_ambiguities": ambiguous,
            "three_world_intersection_checked": True}


def _replay_step(laws, board, goal, bit, history, current, action):
    step = episode_stepper(laws, board, goal, bit)
    state = State(0, board.horizon)
    for past_action, expected_report in history:
        state, report, done, _ = step(state, past_action)
        if report != expected_report or done:
            raise AssertionError(f"invalid physical prefix: {history!r} bit={bit} at {past_action}")
    if state != current:
        raise AssertionError(f"physical prefix reached {state!r}, expected {current!r}")
    return step(state, action)


def qualify(split, seeds):
    """Visit every legal history, including histories each policy would reject.

    Fresh and cached controllers use supplied laws in this gate. The checker
    independently computes feasible policies and costs for each unique belief
    state. Reusing its answer across repeated histories leaves the simulator
    traversal exhaustive, and each controller is queried on every history.
    """
    seeds = list(seeds)
    totals = Counter()
    per_seed = []
    for seed in seeds:
        laws = Rules(seed)
        if split == "drift":
            laws = laws.shifted()
        planners = {name: Planner(name, oracle_model(laws)) for name in ("baby", "cache", "fresh")}
        counts = Counter()
        for family, board in boards(split, seed, laws):
            counts["boards"] += 1
            for goal in laws.goals:
                stack = [(State(0, board.horizon), (0, 1), ())]
                references = {}
                while stack:
                    state, bits, past = stack.pop()
                    counts["histories"] += 1
                    key = (state, bits)
                    if key not in references:
                        references[key] = solve(laws, board, goal, state, bits)
                        counts["states"] += 1
                    possible, fee, optimal = references[key]
                    context = (split, seed, family, goal, state, bits, past)
                    for mode, planner in planners.items():
                        action, reason = planner.decide(board, goal, state)
                        counts["decisions"] += 1
                        if possible:
                            actual_fee = reason["estimated_probe_cost"]
                            if (not reason["feasible"] or action not in optimal or actual_fee is None
                                    or not isclose(actual_fee, fee, abs_tol=1e-10)):
                                raise AssertionError(
                                    f"exact disagreement context={context!r} mode={mode} action={action} "
                                    f"fee={actual_fee!r}; reference actions={optimal!r} fee={fee!r}")
                        else:
                            counts["impossible_checks"] += 1
                            if action != "abstain" or reason["feasible"] or reason["status"] != "infeasible":
                                raise AssertionError(f"impossible disagreement {context!r} {mode} {action}: {reason}")

                    for act in _moves(board, state):
                        partitions = defaultdict(list)
                        for bit in bits:
                            actual = transition(laws, board, goal, state, act, bit)
                            wanted = _expected_step(laws, board, goal, state, act, bit)
                            counts["concrete_transitions"] += 1
                            if actual != wanted:
                                raise AssertionError(f"transition disagreement {context!r} {act} bit={bit}: "
                                                     f"actual={actual!r} expected={wanted!r}")
                            if split == "parser":
                                native = _replay_step(laws, board, goal, bit, past, state, act)
                                counts["physical_stream_transitions"] += 1
                                if native != wanted:
                                    raise AssertionError(f"physical stream disagreement {context!r} {act} "
                                                         f"bit={bit}: native={native!r} expected={wanted!r}")
                            after, report, done, _ = actual
                            if done:
                                counts["terminal_transitions"] += 1
                            else:
                                partitions[(after, report)].append(bit)
                        for (after, report), compatible in partitions.items():
                            stack.append((after, tuple(compatible), past + ((act, report),)))
        per_seed.append({"seed": seed, **counts})
        totals.update(counts)
    return {"split": split, "seeds": seeds, **totals, "per_seed": per_seed, "adverse": adverse_fixtures()}
