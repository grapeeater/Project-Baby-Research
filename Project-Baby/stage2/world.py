"""Paired, evaluator-only production and diagnostic worlds for Stage II."""
from bisect import bisect_right
from dataclasses import dataclass
from hashlib import blake2b
from random import Random
from string import ascii_lowercase

from common import Board, Node, State
from worlds import Stream, StreamCursor, episode_stepper
from .public import Option, Task
from .skill import binding


CONDITIONS = ("stable", "sudden", "gradual", "noisy", "recurrence", "novel")
FALLBACK = .82
LOW = .20
HIGH = .96
GOAL = "dispatch"


class ProductionRules:
    """Private frozen scorer plus separately sampled nonblank sensor reports."""
    goals = (GOAL,)

    def __init__(self, passed):
        self.passed = passed

    def signal(self, badge, bit):
        return str(bit if self.passed[badge] else 1 - bit)

    def accepts(self, goal, bit, action):
        return goal == GOAL and action == f"out{bit}"


class World:
    def __init__(self, seed):
        self.seed = seed
        # Unique visibly ordinary labels, with roles and domains independently
        # drawn from the same alphabet. No spelling convention identifies them.
        names = Random(self._integer("label-permutation")).sample(ascii_lowercase, 8)
        self._pairs = {key: tuple(names[i*2:i*2+2]) for i, key in enumerate(
            ("parcel", "stream", "parcel-novel", "stream-novel"))}
        self._schedules = {}
        self._menus = {}

    def _integer(self, *parts):
        key = "\x00".join(map(str, ("project-baby-II-v1", self.seed, *parts)))
        return int.from_bytes(blake2b(key.encode("ascii"), digest_size=8).digest(), "big")

    def _uniform(self, *parts):
        return (self._integer(*parts) >> 11) * 2**-53

    def _schedule(self, domain, condition):
        key = domain, condition
        if key not in self._schedules:
            ranges = {
                "stable": (), "noisy": (), "sudden": ((31, 73),),
                "gradual": ((28, 63),), "recurrence": ((18, 33), (46, 70), (83, 99)),
                "novel": ((31, 50), (72, 90)),
                "source": ((16, 37), (48, 74), (85, 108), (120, 146)),
            }[condition]
            points = []
            for ordinal, (low, high) in enumerate(ranges):
                candidates = [i for i in range(low, high+1) if i % 10 != 0]
                points.append(candidates[self._integer("onset", *key, ordinal) % len(candidates)])
            self._schedules[key] = tuple(points)
        return self._schedules[key]

    def _toll(self, domain, i):
        # Both possible physical branches are tolled once per shuffled block.
        # The menu cannot signal a regime: the condition is absent from the key.
        key = domain, i // 12
        if key not in self._menus:
            order = [0, 1] + [None]*10
            Random(self._integer("fee-block", *key)).shuffle(order)
            self._menus[key] = tuple(order)
        return self._menus[key][i % 12]

    def round(self, domain, condition, i):
        if domain not in ("parcel", "stream") or condition not in (*CONDITIONS, "source"):
            raise ValueError("Unknown domain or condition")
        length = 160 if condition == "source" else 120
        if condition == "source" and domain != "parcel":
            raise ValueError("The source curriculum contains parcel tasks only")
        if type(i) is not int or not 0 <= i < length:
            raise ValueError(f"Round index must be in [0,{length})")
        key = domain+"-novel" if condition == "novel" else domain
        target, fixed = self._pairs[key]
        physical = (target, fixed) if self._integer("physical-roles", key) % 2 else (fixed, target)
        onsets = self._schedule(domain, condition)
        q = _target_probability(condition, i, onsets)
        probabilities = {target:q, fixed:FALLBACK}
        # The public schedule depends on the domain and round, never on a
        # regime, success, payload, chosen action, or changing parameter.
        def public_draw(name, choices):
            return choices[self._integer("menu", domain, i, name) % len(choices)]
        reward = public_draw("reward", (.8, 1.4, 2.1))
        probe_fee = round(reward * public_draw("test-fee", (.003, .015, .06, .15)), 5)
        toll = self._toll(domain, i)
        prices = tuple(round(reward * ((1.0 if j == toll else .02) if toll is not None
                             else public_draw(f"route-{j}", (.03, .13, .29))), 4) for j in (0,1))
        options = tuple(Option(b, fee) for b, fee in zip(physical, prices))
        if public_draw("order", (False, True)):
            options = options[::-1]
        task = Task(options=options, probe_fee=probe_fee, reward=reward)
        hidden = (domain, condition, i)
        payload = self._integer("payload", *hidden) % 2
        production = {b:self._uniform("production", *hidden, b) < p for b,p in probabilities.items()}
        diagnostic = {b:self._uniform("bench-test", *hidden, b) < p for b,p in probabilities.items()}
        month = 1 + self._integer("first-field", *hidden) % 12
        other = 1 + (month - 1 + 1 + self._integer("second-offset", *hidden) % 11) % 12
        return Episode(task=task, probabilities=probabilities, target_badge=target, change_points=onsets,
                       sentinel=toll is not None and physical[toll] == target, _domain=domain,
                       _physical=physical, _payload=payload, _correct=production, _bench=diagnostic,
                       _numbers=(month,other))


def _target_probability(condition, i, onsets):
    if condition == "noisy":
        return .60
    period = bisect_right(onsets, i)
    if condition == "novel":
        return (.94, .36, .64)[period]
    if condition == "gradual" and period:
        # First changed round counts as 1/30 of the move. At +29 the new
        # probability is reached and held through the end of the family.
        return LOW + (HIGH-LOW) * min((i-onsets[0]+1)/30, 1.)
    return HIGH if period % 2 else LOW


@dataclass
class Episode:
    """Private trial handle. Only task, paid diagnostics and scores reach the scheduler."""
    task: Task
    probabilities: dict
    target_badge: str
    change_points: tuple
    sentinel: bool
    _domain: str
    _physical: tuple
    _payload: int
    _correct: dict
    _bench: dict
    _numbers: tuple
    _tested: bool = False
    _finished: bool = False

    def probe(self, badge):
        if self._finished or self._tested or badge not in self.probabilities:
            raise ValueError("At most one offered badge can be tested before commitment")
        self._tested = True
        # A known test object has payload zero. A wrong nonblank reads one.
        test_report = "0" if self._bench[badge] else "1"
        return test_report == "0"

    def execute(self, option_index):
        if self._finished or type(option_index) is not int or not 0 <= option_index < len(self.task.options):
            raise ValueError("Choose one available route, once")
        option = self.task.options[option_index]
        route = self._physical.index(option.badge)
        rules = ProductionRules(self._correct)
        if self._domain == "parcel":
            success, log = self._parcel(route, rules)
        else:
            success, log = self._stream(route, rules)
        self._finished = True
        log.update(reader_badge=option.badge, route_fee=option.fee, production_ticks=4,
                   diagnostic_ticks=int(self._tested), total_ticks=4 + int(self._tested))
        return success, log

    def _parcel(self, route, rules):
        prices = {option.badge:option.fee for option in self.task.options}
        first, second = self._physical
        board = Board((Node(".",0,(1,2)), Node(first,prices[first],(3,)),
                       Node(second,prices[second],(3,)), Node(".",0,(),True)), 4)
        step = episode_stepper(rules, board, GOAL, self._payload)
        state = State(remaining=4)
        turn = f"go{route}"
        state, _, _, _ = step(state, turn)
        state, report, _, _ = step(state, "read")
        state, _, _, _ = step(state, "go0")
        output = binding()[report]
        _, _, done, success = step(state, output)
        if not done:
            raise RuntimeError("Parcel did not terminate")
        return success, dict(actions=[turn,"read","go0",output], reading=report,
                             retained_bytes=0, output=output)

    def _stream(self, route, rules):
        # Stage I's physical non-seekable queue. Both field outcomes are
        # encoded privately when the record is created. Only one is read.
        first, second = self._physical
        a, b = self._numbers
        payload = f"{a:02}/{b:02}".encode("ascii")
        def field(badge):
            return f"{badge}={rules.signal(badge,self._payload)}".encode("ascii")
        cursor = StreamCursor((field(first), b".=-", field(second)), payload)
        cursor.consume(copy=route==0)
        cursor.consume(copy=False)
        report = cursor.read()
        output = binding()[report]
        iso = Stream.emit(cursor.payload, output == "out1")
        expected_month, expected_day = (b,a) if self._payload else (a,b)
        success = iso == f"2001-{expected_month:02}-{expected_day:02}"
        return success, dict(actions=["consume+retain" if route==0 else "consume", "consume","read",output],
                             reading=report, retained_bytes=len(cursor.slot or b""), parsed_date=iso, output=output)
