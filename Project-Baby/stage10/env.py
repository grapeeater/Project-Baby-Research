"""Private worlds. Learners see only `Scene`, the dials, the held colour and action outcomes."""
from dataclasses import dataclass
from random import Random

FAMILIES = ("bench", "yard")
CONDITIONS = ("stable", "sudden", "gradual", "return")
TOP = 2          # a target is complete at dial 2
EPISODES = 60
MAX_ACTIONS = 60
SLACK = 2


@dataclass(frozen=True)
class Scene:
    """Everything public about one task."""
    family: str
    targets: tuple      # ((shape, colour), ...)
    goals: tuple        # target indices
    items: tuple        # item colours (yard only)


@dataclass(frozen=True)
class Law:
    axis: tuple         # marking deciding the choice at each dial step
    choice: tuple       # choice[step][marking value] -> 0..3
    gate_axis: int
    gate: tuple         # gate[value] -> prerequisite value or None

    def right(self, step, marking):
        return self.choice[step][marking[self.axis[step]]]


class World:
    def __init__(self, family, seed):
        self.family = family
        self.seed = seed
        rng = Random(f"toddler-law/{family}/{seed}")
        order = rng.sample(range(4), 4)           # prerequisite chain order[0] <- [1] <- [2]
        gate = [None] * 4
        gate[order[1]], gate[order[2]] = order[0], order[1]
        self.order = tuple(order)
        axis = (rng.randrange(2), rng.randrange(2))
        choice = tuple(tuple(rng.sample(range(4), 4)) for _ in range(TOP))
        gate_axis = rng.randrange(2)
        self.a = Law(axis, choice, gate_axis, tuple(gate))
        self.step_changed = rng.randrange(TOP)
        # When one marking decides both, leave the first two links of the chain unchanged
        # so that tasks untouched by the change can exist.
        pool = order[2:] if axis[self.step_changed] == gate_axis else list(range(4))
        self.affected = tuple(rng.sample(pool, 2))
        swapped = list(choice[self.step_changed])
        i, j = self.affected
        swapped[i], swapped[j] = swapped[j], swapped[i]
        changed = list(choice)
        changed[self.step_changed] = tuple(swapped)
        self.b = Law(axis, tuple(changed), gate_axis, tuple(gate))
        column = rng.sample(range(4), 4)
        self.held_out = tuple((s, column[s]) for s in range(4))
        self.pairs = tuple((s, c) for s in range(4) for c in range(4) if column[s] != c)

    def law(self, condition, episode):
        """Which law governs a learning episode."""
        if condition == "stable":
            return self.a
        if condition == "sudden":
            return self.a if episode < 30 else self.b
        if condition == "return":
            return self.b if 20 <= episode < 40 else self.a
        if condition == "gradual":
            if episode < 20:
                return self.a
            if episode >= 40:
                return self.b
            draw = Random(f"toddler-gradual/{self.family}/{self.seed}/{episode}").random()
            return self.b if draw < (episode - 19) / 21 else self.a
        raise ValueError("Unknown condition " + condition)

    def _pick(self, rng, value, pool, banned):
        """A marking pair with this prerequisite-marking value, avoiding changed values."""
        options = [p for p in pool if p[self.a.gate_axis] == value
                   and p[self.a.axis[self.step_changed]] not in banned]
        return rng.choice(options) if options else None

    def scene(self, kind, index):
        """kind: train, combo, layout or unaffected."""
        rng = Random(f"toddler-scene/{self.family}/{self.seed}/{kind}/{index}")
        axis = self.a.gate_axis
        banned = self.affected if kind == "unaffected" else ()
        pool = list(self.pairs)
        for _ in range(1000):
            depth = rng.randrange(1, 4) if kind == "train" else rng.randrange(2, 4)
            if depth == 1:
                values = [rng.choice((self.order[0], self.order[3]))]
            else:
                values = list(self.order[:depth])
            extra = [self.order[3]] if self.order[3] not in values else []
            source = self.held_out if kind == "layout" else pool
            chain = []
            for value in values:
                chain.append(self._pick(rng, value, source, banned))
            distractor = [self._pick(rng, v, pool, banned) for v in extra]
            if None in chain:
                continue
            targets = chain + [p for p in distractor if p is not None]
            if len({p[axis] for p in targets}) != len(targets):
                continue
            order = rng.sample(range(len(targets)), len(targets))
            shown = tuple(targets[i] for i in order)
            goals = (order.index(len(chain) - 1),)
            items = tuple(rng.sample(range(4), 4)) if self.family == "yard" else ()
            return Scene(self.family, shown, goals, items)
        raise RuntimeError("No scene satisfies the request")


class Episode:
    def __init__(self, scene, law):
        self.scene = scene
        self.law = law
        self.dials = [0] * len(scene.targets)
        self.held = None

    def blocked(self, target):
        axis = self.law.gate_axis
        need = self.law.gate[self.scene.targets[target][axis]]
        return need is not None and any(
            marking[axis] == need and self.dials[i] < TOP
            for i, marking in enumerate(self.scene.targets) if i != target)

    def solved(self):
        return all(self.dials[g] == TOP for g in self.scene.goals)

    def step(self, action):
        """Returns True if a dial advanced."""
        verb = action[0]
        if verb == "take" and self.scene.family == "yard":
            self.held = self.scene.items[action[1]]
            return False
        if verb == "press" and self.scene.family == "bench":
            target, choice = action[1], action[2]
        elif verb == "use" and self.scene.family == "yard" and self.held is not None:
            target, choice = action[1], self.held
        else:
            raise ValueError("Not an action of this family")
        dial = self.dials[target]
        ok = (dial < TOP and not self.blocked(target)
              and choice == self.law.right(dial, self.scene.targets[target]))
        if ok:
            self.dials[target] += 1
            if verb == "use":
                self.held = None
        return ok

    def shortest(self):
        """Actions an informed agent needs from the start."""
        axis = self.law.gate_axis
        needed = set(self.scene.goals)
        grew = True
        while grew:
            grew = False
            for target in list(needed):
                need = self.law.gate[self.scene.targets[target][axis]]
                for i, marking in enumerate(self.scene.targets):
                    if need is not None and marking[axis] == need and i not in needed:
                        needed.add(i)
                        grew = True
        per_step = 2 if self.scene.family == "yard" else 1
        return per_step * TOP * len(needed)
