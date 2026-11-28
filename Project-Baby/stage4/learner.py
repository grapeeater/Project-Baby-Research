"""Public-feedback action models and acquired station procedures.

All algorithms share the observable wire subgoal planner, action vocabulary,
episode-local rejection memory and revision policy. No simulator imports.
"""
from dataclasses import dataclass
from math import exp, log
from collections import defaultdict


METHODS = ("baby", "tree", "options", "conjunction", "no_skills", "blank")
BUTTONS = tuple(range(4))
FULL = 15


@dataclass
class Cell:
    """Surviving buttons and the last actually observed advancing transition."""
    allowed: int = FULL
    witness: int = 0
    button: int = -1


def normalize(values):
    s = sum(values)
    return tuple(x / s for x in values)


def features(key, axis):
    return key[:0] if axis == 0 else key[:1] if axis == 1 else key[1:] if axis == 2 else key


def possible(mask):
    return [b for b in BUTTONS if mask & (1 << b)]


def frequencies(masks):
    counts = [.05] * 4
    for mask in masks:
        bs = possible(mask)
        for b in bs:
            counts[b] += 1 / len(bs)
    return normalize(counts)


def entropy(probs):
    return -sum(p * log(p) for p in probs if p)


def fit_tree(data):
    """Categorical ID3 action model. A partial label spreads mass over legal buttons."""
    distribution = frequencies(mask for _, mask in data)
    if not data:
        return distribution, None, {}
    partitions = []
    for axis in (0, 1):
        groups = defaultdict(list)
        for key, mask in data:
            groups[key[axis]].append(mask)
        conditional = sum(len(group) * entropy(frequencies(group)) for group in groups.values())
        partitions.append((conditional / len(data), axis, groups))
    _, axis, groups = min(partitions, key=lambda r: (r[0], r[1]))
    return distribution, axis, {v: frequencies(masks) for v, masks in groups.items()}


def fit_roles(data):
    """Bayesian selection of role partitions with an explicit local-exception component.

    At each visible level a projected role predicts a shared categorical command.
    Each observed full description may be an exception with prior probability .08.
    Distinct descriptions each contribute one constraint. Repetitions of a button
    on an already-known description cannot manufacture evidence for substitution.
    """
    models = []
    for axis in range(4):
        logs = defaultdict(lambda: [0.] * 4)
        for key, mask in data:
            compatible = mask.bit_count() / 4
            group = logs[features(key, axis)]
            for b in BUTTONS:
                group[b] += log(.08 * compatible + .92 * bool(mask & (1 << b)))
        log_evidence = 0.
        groups = {}
        for group, values in logs.items():
            maximum = max(values)
            masses = [exp(v - maximum) for v in values]
            log_evidence += maximum + log(sum(masses) / 4)
            groups[group] = normalize(masses)
        models.append((log_evidence, groups))
    largest = max(m[0] for m in models)
    weights = normalize([exp(m[0] - largest) for m in models])
    return weights, [m[1] for m in models]


class Controller:
    def __init__(self, method="baby"):
        if method not in METHODS:
            raise ValueError("Unknown method " + str(method))
        self.method = method
        self.cells = [{} for _ in range(3)]
        self.scripts = {}
        self.gate = [[0, 0] for _ in range(3)]  # matched blocked/released, successes with missing inputs
        self.steps = 0
        self.revisions = 0
        self.first_skill = None
        self.start(None)

    def start(self, task):
        """Episode-local information is discarded even across identical layouts."""
        self.failed = {}
        self.segments = {}
        self.bound = {}
        self.fits = {}
        self.predictions = {}
        self.last = {}
        self.last_update = {}
        self.parents = {}
        if task is not None:
            for parent, child in task.links:
                self.parents.setdefault(child, []).append(parent)
        self.expanded = 0

    def _scores(self, key, level):
        cached = self.predictions.get((key, level))
        if cached is not None:
            return cached
        cell = self.cells[level].get(key)
        mask = cell.allowed if cell is not None else FULL
        if self.method in ("blank", "conjunction") or mask.bit_count() == 1:
            base = (.25,) * 4
        else:
            model = self.fits.get(level)
            tree = self.method in ("tree", "options")
            if model is None:
                rows = [(k, c.allowed) for k, c in self.cells[level].items()]
                model = fit_tree(rows) if tree else fit_roles(rows)
                self.fits[level] = model
            if tree:
                distribution, axis, branches = model
                base = branches.get(key[axis], distribution) if axis is not None else distribution
            else:
                weights, partitions = model
                base = tuple(sum(w * (.02 + .92 * table.get(features(key,i), (.25,)*4)[b])
                                 for i,(w,table) in enumerate(zip(weights, partitions))) for b in BUTTONS)
        result = normalize([v if mask & (1 << b) else 0. for b,v in enumerate(base)])
        self.predictions[key,level] = result
        return result

    def _target(self, task, state, i, path):
        if state[i] == 3 or i in path:
            return None
        d = state[i]
        missing = [p for p in self.parents.get(i, ()) if state[p] != 3]
        exhausted = self.failed.get((i,d,not missing), 0) == FULL
        confirms, refutes = self.gate[d]
        if missing and (exhausted or confirms > refutes):
            for parent in missing:
                active = self._target(task, state, parent, path | {i})
                if active is not None:
                    return active
        return None if exhausted else i

    def choose(self, task, state, remaining):
        self.expanded = 0
        self.last = dict(mode="stop", skill=None, origin=None, script=None, station=None,
                         level=None, button=None, expanded=0, confidence=0.)
        if remaining <= 0:
            return None
        i = None
        for goal in task.goals:
            i = self._target(task,state,goal,set())
            if i is not None:
                break
        if i is None:
            return None
        key, d = tuple(task.attrs[i]), state[i]
        ready = all(state[p] == 3 for p in self.parents.get(i, ()))
        rejected = self.failed.get((i,d,ready), 0)
        available = [b for b in BUTTONS if not rejected & (1 << b)]
        if not available:
            return None
        # A bound script consumes real primitive actions. After binding, later
        # steps skip action-model queries until failure, obstruction or completion.
        use_macros = self.method in ("baby", "options")
        script = self.bound.get(i)
        if script is not None and script[d] not in available:
            self.bound.pop(i, None)
            script = None
        if script is None and use_macros and d == 0 and self.scripts:
            scores = [self._scores(key, j) for j in range(3)]
            self.expanded += 3 * len(BUTTONS)
            # Only predict a full procedure when each transition has positive
            # evidence and is reasonably resolved; otherwise use primitive planning.
            proposal = tuple(max(BUTTONS, key=row.__getitem__) for row in scores)
            if (proposal in self.scripts and proposal[0] in available
                and all(row[b] > .50 for row,b in zip(scores,proposal))):
                self.bound[i] = script = proposal
        if script is None:
            scores = self._scores(key,d)
            b = max(available, key=scores.__getitem__)
            self.expanded += len(available)
            confidence = scores[b]
            mode = "model" if confidence > .25 else "explore"
            origin = skill = None
        else:
            b = script[d]
            confidence = None  # following an archived procedure, no new probability query
            origin = list(self.scripts[script])
            skill = ".".join(map(str,script))
            mode = "procedure"
        self.last = dict(mode=mode, skill=skill, origin=origin,
                         script=list(script) if script is not None else None,
                         station=i, level=d, button=b, expanded=self.expanded, confidence=confidence)
        return i,b

    def observe(self, task, before, action, after, learn=True):
        i,b = action
        d, key = before[i], tuple(task.attrs[i])
        if not 0 <= d < 3 or b not in BUTTONS:
            raise ValueError("Expected an action on an unfinished station")
        bit = 1 << b
        ready = all(before[p] == 3 for p in self.parents.get(i, ()))
        advanced = after[i] > d
        if not advanced:
            self.failed[i,d,ready] = self.failed.get((i,d,ready), 0) | bit
            self.bound.pop(i, None)
        if learn:
            self.steps += 1
        self.last_update = dict(revision=False, discovered_skill=None, step=self.steps,
                                evidence_key=list(key), gate_confirmed=False, advanced=advanced)
        if not learn or self.method == "blank":
            return
        # While a visible wire is unsatisfied a failure has two explanations.
        # Keep it as conditional evidence; do not mark a button as globally wrong.
        if advanced and not ready:
            self.gate[d][1] += 1
        if advanced and ready and self.failed.get((i,d,False), 0) & bit:
            self.gate[d][0] += 1
            self.last_update["gate_confirmed"] = True
        if not advanced and not ready:
            return
        cell = self.cells[d].setdefault(key, Cell())
        old = cell.allowed
        contradiction = (advanced and not old & bit) or (not advanced and old == bit)
        if contradiction:
            cell.allowed, cell.button, cell.witness = FULL,-1,0
            self.revisions += 1
            self.last_update["revision"] = True
        if advanced:
            cell.allowed, cell.button, cell.witness = bit,b,self.steps
            self.segments.setdefault(i, {})[d] = (b,self.steps)
        else:
            cell.allowed &= ~bit
        if not cell.allowed:
            raise ValueError("No possible command after contradiction repair")
        if old != cell.allowed:
            self.fits.pop(d,None)
            self.predictions = {k:v for k,v in self.predictions.items() if k[1] != d}
        segments = self.segments.get(i, {})
        if advanced and after[i] == 3 and set(segments) == {0,1,2}:
            script = tuple(segments[j][0] for j in range(3))
            if self.method in ("baby","options") and script not in self.scripts:
                self.scripts[script] = tuple(segments[j][1] for j in range(3))
                self.last_update["discovered_skill"] = ".".join(map(str,script))
                if self.first_skill is None:
                    self.first_skill = self.steps

    def learned_state(self):
        """Complete persistent state as JSON values, free of current task and episode scratch."""
        return dict(method=self.method, steps=self.steps, revisions=self.revisions, first_skill=self.first_skill,
                    cells=[[[*key,c.allowed,c.button,c.witness] for key,c in sorted(table.items())]
                           for table in self.cells],
                    gate=[r[:] for r in self.gate],
                    scripts=[[list(s),list(ids)] for s,ids in sorted(self.scripts.items())])

    def public_report(self):
        return dict(steps=self.steps, first_skill=self.first_skill, revisions=self.revisions,
                    skills=len(self.scripts), learned_cells=sum(map(len,self.cells)),
                    gate=[r[:] for r in self.gate],
                    procedures=[dict(script=list(s),origin=list(ids)) for s,ids in sorted(self.scripts.items())])
