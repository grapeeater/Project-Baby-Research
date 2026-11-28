"""Experience driver. Only the public arguments at decide/observe reach a learner."""
import hashlib
import json
import random
from dataclasses import asdict
from time import perf_counter_ns

from accounting import resident_bytes
from brain import Model, Planner
from common import State, legal
import worlds


def exploration(seed, phase, count, rules):
    # Independent random choices. Neither a policy nor an optimal trace generator.
    rng = random.Random(f'public-explorer/{phase}/{seed}')
    payloads = random.Random(f'private-payload/{phase}/{seed}')
    cases = worlds.boards('train' if phase == 'discover' else 'drift', seed, rules)
    for episode in range(count):
        label, board = rng.choice(cases)
        goal = rng.choice(rules.goals)
        bit = payloads.randrange(2)
        state = State(remaining=board.horizon)
        while True:
            choices = [a for a in legal(board, state) if a not in ('read', 'abstain')]
            if not state.used and rng.random() < 0.48:
                action = 'read'
            else:
                action = rng.choice(choices)
            after, emission, done, success = worlds.transition(rules, board, goal, state, action, bit)
            yield episode, label, board, goal, state, action, emission, after, done, success
            if done:
                break
            state = after


def event(stage, domain, scenario, method, episode, goal, board, state, action, emission,
          after, done, success, reason, changes, memory=None):
    public = asdict(state)
    current = board.nodes[state.node]
    public.update(badge=current.badge, read_fee=current.price, legal=legal(board, state))
    if state.remaining == board.horizon:
        public['route'] = [asdict(n) for n in board.nodes]
    return dict(stage=stage, domain=domain, scenario=scenario, method=method, episode=episode,
                goal=goal, observation=public, action=action,
                outcome=dict(emission=emission, next_state=asdict(after), ended=done,
                             fee=current.price if action == 'read' else 0,
                             result='abstained' if action == 'abstain' else
                             'success' if done and success else 'failed' if done else 'continue'),
                reason=reason, change=changes, learned_bytes=memory,
                success=success if done else None)


def make_agent(method):
    if method == 'gru':
        from recurrent import RecurrentModel
        model = RecurrentModel()
    else:
        model = Model()
    return Planner('cache' if method == 'gru' else method, model)


def episodes(cases, rules, seed, stage, cycles):
    for cycle in range(cycles):
        suite = [(label, board, goal, bit) for label, board in cases
                 for goal in rules.goals for bit in (0, 1)]
        rng = random.Random(f'episode-order/{stage}/{seed}/{cycle}')
        rng.shuffle(suite)
        for label, board, goal, bit in suite:
            yield cycle, label, board, goal, bit


def evaluate(learner, rules, board, goal, bit, *, decision_ms=500):
    state = State(remaining=board.horizon)
    step = worlds.episode_stepper(rules, board, goal, bit)
    while True:
        start = perf_counter_ns()
        action, reason = learner.decide(board, goal, state)
        duration = perf_counter_ns() - start
        if duration > decision_ms * 1_000_000 or reason['status'].startswith('search limit'):
            raise TimeoutError(f'decision budget exceeded ({duration} ns, {reason["status"]})')
        after, emitted, done, success = step(state, action)
        yield state, action, reason, after, emitted, done, success, duration
        if done:
            break
        state = after


def public_record(record):
    episode, label, board, goal, state, action, emission, after, done, score = record
    # No family ID, generator state or hidden payload enters the model.
    return [episode, asdict(board), goal, asdict(state), action, emission, asdict(after), done, score]


def update_digest(digest, record):
    digest.update(json.dumps(public_record(record), sort_keys=True, separators=(',', ':')).encode())
    digest.update(b'\n')


def demo(seed=41):
    """A local session with initial ignorance, paid exploration, transfer and drift."""
    rules = worlds.Rules(seed)
    agent = make_agent('baby')
    def demonstrations(split, phase, rulebook):
        cases = worlds.boards(split, seed, rulebook)
        for index, (_, label, board, goal, bit) in enumerate(episodes(cases, rulebook, seed, phase, 1)):
            for state, action, reason, after, emitted, done, success, _ in evaluate(
                    agent, rulebook, board, goal, bit):
                yield event(phase, split, label, 'baby', index, goal, board, state, action, emitted,
                            after, done, success, reason, [], resident_bytes(agent))
    yield from demonstrations('train', 'cold', rules)
    for phase, n, book in [('discover', 160, rules), ('adapt', 64, rules.shifted())]:
        for record in exploration(seed, phase, n, book):
            index, label, board, goal, state, action, emission, after, done, success = record
            changes = agent.model.observe(board, goal, state, action, emission, success)
            yield event(phase, 'parcel' if phase == 'discover' else 'drift', label, 'baby',
                        index, goal, board, state, action, emission, after, done, success,
                        {'policy': 'shared randomized explorer'}, changes, resident_bytes(agent))
        if phase == 'discover':
            yield from demonstrations('parcel', 'parcel', rules)
            yield from demonstrations('parser', 'parser', rules)
            yield from demonstrations('drift', 'drift_before', rules.shifted())
        else:
            yield from demonstrations('drift', 'drift_after', book)
