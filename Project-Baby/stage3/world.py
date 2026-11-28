"""Private Stage III benchmark. The controller sees a work order, paid samples
and its own production outcome. It never receives this simulator or its laws.
"""
from bisect import bisect_right
from dataclasses import dataclass, field
from hashlib import blake2b
from random import Random
from string import ascii_lowercase

from stage2.public import Option, Task as TwoRouteTask
from stage2.world import Episode as PhysicalEpisode


CONDITIONS = ("stable", "delayed", "coupled", "switching")
LENGTH = {"source":512, "retention":64, **dict.fromkeys(CONDITIONS,128)}
COUPLED_LAWS = ((.94,.38), (.22,.90))
LAWS = {"stable": ((.82,.72), (.82,.72)), "delayed": ((.94,.72), (.18,.72)),
        "coupled": COUPLED_LAWS, "switching": ((.24,.78), (.91,.78))}


@dataclass(frozen=True)
class Task(TwoRouteTask):
    """Nonbinding client hint about whether the work is part of a batch."""
    cue: str


@dataclass
class Episode(PhysicalEpisode):
    _sampled: set = field(default_factory=set, init=False, repr=False)

    def probe(self, badge):
        if self._finished or badge not in self._bench or badge in self._sampled or len(self._sampled) >= 2:
            raise ValueError("Each offered diagnostic can be executed only once before production")
        self._sampled.add(badge)
        self._tested = True
        return self._bench[badge]

    def execute(self, option_index):
        success, details = super().execute(option_index)
        details.update(diagnostic_ticks=len(self._sampled), total_ticks=4+len(self._sampled))
        return success, details


class World:
    def __init__(self, seed):
        self.seed = seed
        labels = Random(self._bits("labels")).sample(ascii_lowercase, 4)
        self._pairs = {"parcel": tuple(labels[:2]), "stream": tuple(labels[2:])}
        self._sequences = {}

    def _bits(self, *keys):
        joined = "\0".join(str(k) for k in ("Baby-III-benchmark-v1", self.seed, *keys))
        return int.from_bytes(blake2b(joined.encode("ascii"), digest_size=8).digest(), "big")

    def _u(self, *keys):
        return (self._bits(*keys) >> 11) * 2**-53

    def _choice(self, choices, *keys):
        return choices[self._bits(*keys) % len(choices)]

    def _sequence(self, domain, condition):
        key = domain, condition
        if key in self._sequences:
            return self._sequences[key]
        length = LENGTH[condition]
        chunk = 16 if condition in ("source","retention") else length
        laws = []
        for offset in range(0,length,chunk):
            motif = CONDITIONS[(offset//chunk) % len(CONDITIONS)] if chunk==16 else condition
            if motif == "stable":
                ranges = ()
            elif chunk == 16:
                ranges = ((6,11),)
            else:
                ranges = {
                    "delayed": ((23,47), (79,103)),
                    "coupled": ((8,17),(26,38),(49,62),(75,91),(103,117)),
                    "switching": ((14,29),(47,69),(86,110)),
                }[motif]
            points = [lo + self._bits("private-onset", domain, condition, offset, j) % (hi-lo+1)
                      for j,(lo,hi) in enumerate(ranges)]
            start = self._bits("private-hidden-mode", domain, condition, offset) % 2
            for local in range(chunk):
                mode = (start + bisect_right(points,local)) % 2
                laws.append((motif, local, LAWS[motif][mode]))
        changes = tuple(i for i in range(1,length) if laws[i][2] != laws[i-1][2])
        self._sequences[key] = laws, changes
        return laws, changes

    def _menu(self, domain, condition, i, motif, local):
        # Public work-order randomness uses disjoint keys from private modes,
        # onsets, samples and payloads. A market can have different workloads.
        key = domain, condition, i
        group = i//8
        batch_rate = {"stable":.20, "delayed":.85, "coupled":.60, "switching":.45}[motif]
        bundled = self._u("public-order-style",domain,condition,group) < batch_rate
        if motif == "delayed" and local < 8:
            bundled = True  # a complete initial primer and its later open jobs
        cue_is_batch = bundled ^ (self._u("public-client-hint", *key) < .22)
        cue = "batch" if cue_is_batch else "single"
        # Reward and ordinary route fees recur within a real eight-job work
        # order. Spot contracts independently draw their economics each job.
        contract = ("bundle", group) if bundled else ("spot",i)
        terms = (domain, condition, *contract)
        reward = self._choice((.8,1.,1.6,2.1),"public-reward",*terms)
        fees = tuple(self._choice((.025,.095,.19,.27),"public-route",*terms,j) for j in (0,1))
        price = self._choice((.003,.015,.055,.18),"public-sample",*key)
        if motif == "stable" and not bundled:
            price = self._choice((.055,.18,.27),"public-short-fee",*key)
        if motif == "delayed" and bundled:
            if local % 8 < 2:
                fees, price = (.99,.015), .006
            else:
                fees, price = (.035,.035), .18
        if motif == "coupled" and local % 8 == 0:
            fees, price = (.25,.02), .015
        labels = self._pairs[domain]
        options = tuple(Option(badge,round(fee*reward,6)) for badge,fee in zip(labels,fees))
        if self._bits("public-order",*key) % 2:
            options = options[::-1]
        return Task(options,round(price*reward,6),reward,cue), fees

    def round(self, domain, condition, i):
        if domain not in self._pairs or condition not in LENGTH:
            raise ValueError("Unknown Stage III job domain or condition")
        if condition in ("source", "retention") and domain!="parcel":
            raise ValueError("Source-style jobs are parcel work")
        if type(i) is not int or not 0 <= i < LENGTH[condition]:
            raise ValueError("Stage III job index outside the finite branch")
        laws, changes = self._sequence(domain,condition)
        motif, local, pair = laws[i]
        task, fees = self._menu(domain,condition,i,motif,local)
        labels = self._pairs[domain]
        probabilities = dict(zip(labels,pair))
        key = domain, condition, i
        hits = {b:self._u("production",*key,b)<q for b,q in probabilities.items()}
        probes = {b:self._u("calibration",*key,b)<q for b,q in probabilities.items()}
        first = 1 + self._bits("date-month",*key) % 12
        second = 1 + (first + self._bits("date-offset",*key) % 11) % 12
        physical = labels if self._bits("physical-route-order",domain) % 2 else labels[::-1]
        return Episode(task,probabilities,labels[0],changes,fees==(.99,.015),domain,
                       physical,self._bits("payload",*key)%2,hits,probes,(first,second))
