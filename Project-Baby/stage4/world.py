"""Private, seeded button-and-interlock workbench. Evaluator imports only."""
from collections import deque
from dataclasses import dataclass
from hashlib import blake2b
from random import Random

from .public import Task, goal_reached


PHASES = ("source", "transfer", "composition", "conventional", "change", "retention")


def _rng(seed, *keys):
    source = repr(("button-bench-IV-v1", seed, *keys)).encode("ascii")
    return Random(int.from_bytes(blake2b(source, digest_size=16).digest(), "big"))


@dataclass(slots=True)
class Episode:
    task: Task
    state: tuple[int, ...]
    buttons: tuple[tuple[int, int, int], ...]

    def step(self, action):
        if (not isinstance(action, (list, tuple)) or len(action) != 2 or
                any(type(part) is not int for part in action)):
            raise ValueError("A primitive press needs a station address and button index")
        station, button = action
        if not 0 <= station < len(self.state) or not 0 <= button < 4:
            raise ValueError("Unaddressable primitive")
        dial = self.state[station]
        if dial < 3 and self.buttons[station][dial] == button:
            blocked = dial == 2 and any(self.state[src] != 3 for src,dst in self.task.links if dst == station)
            if not blocked:
                self.state = self.state[:station] + (dial+1,) + self.state[station+1:]
        return self.state


class World:
    """The two markings can each be predictive, depending on the local step.

    A minority of source objects have genuinely joint commands for one step.
    One ordinary marking combination per row is never a source target, decoy
    or prerequisite. Seeded permutations break cross-world symbol shortcuts.
    """
    def __init__(self, seed):
        self.seed = seed
        rng = _rng(seed, "law")
        shapes = rng.sample(range(6), 6)
        colors = rng.sample(range(4), 4)
        self.swap_axes = bool(rng.randrange(2))
        self._shape = {value:i for i,value in enumerate(shapes)}
        self._color = {value:i for i,value in enumerate(colors)}
        # Every ordinary pair has at least one shape-based and one color-based
        # command. Which dial each governs is permuted independently per world.
        self.axes = [0, 1, rng.randrange(2)]
        rng.shuffle(self.axes)
        self._shape_commands = [rng.sample(range(4),4) + [rng.randrange(4) for _ in range(2)] for _ in range(3)]
        self._color_commands = [rng.sample(range(4),4) for _ in range(3)]
        self._joint = {s:rng.sample(range(4),4) for s in range(4,6)}
        if self._joint[4] == self._joint[5]:
            self._joint[5] = self._joint[5][1:] + self._joint[5][:1]
        self._joint_level = rng.randrange(3)
        self._change_level = self.axes.index(1)
        self._change_color = rng.randrange(4)
        self._change_jump = rng.randrange(1,4)

        held_columns = rng.sample(range(4),4)
        def physical(s,c):
            return (colors[c], shapes[s]) if self.swap_axes else (shapes[s], colors[c])
        self.transfer_pairs = tuple(physical(s,c) for s,c in enumerate(held_columns))
        self.ordinary_pairs = tuple(physical(s,c) for s in range(4) for c in range(4) if c!=held_columns[s])
        self.joint_pairs = tuple(physical(s,c) for s in range(4,6) for c in range(4))
        self.source_pairs = tuple(rng.sample(self.ordinary_pairs+self.joint_pairs,20))
        self.changed_pairs = tuple(pair for pair in self.ordinary_pairs if self._indices(pair)[1]==self._change_color)
        self.unaffected_pairs = tuple(pair for pair in self.ordinary_pairs if pair not in self.changed_pairs)

    def _indices(self, pair):
        shape,color = (pair[1],pair[0]) if self.swap_axes else pair
        return self._shape[shape], self._color[color]

    def commands(self, pair, changed=False):
        """Scorer-only command table for one station; never in a public task."""
        s,c = self._indices(pair)
        choices = []
        for level,axis in enumerate(self.axes):
            if s>=4 and level==self._joint_level:
                button=self._joint[s][c]
            else:
                button=(self._shape_commands[level][s] if axis==0 else self._color_commands[level][c])
            if changed and s<4 and c==self._change_color and level==self._change_level:
                button=(button+self._change_jump)%4
            choices.append(button)
        return tuple(choices)

    def _order(self, population, phase, i):
        # Each aligned cycle uses each admissible target once. No cycle index
        # or phase tag is included in a work order.
        cycle,slot=divmod(i,len(population))
        rng=_rng(self.seed,"target-order",phase,cycle)
        return rng.sample(population,len(population))[slot]

    def episode(self, phase, i):
        if phase not in PHASES or type(i) is not int or i<0:
            raise ValueError("Unknown phase or episode address")
        rng = _rng(self.seed,"order",phase,i)
        population = {"source":self.source_pairs, "transfer":self.transfer_pairs,
                      "composition":self.source_pairs, "conventional":self.joint_pairs,
                      "change":self.changed_pairs, "retention":self.unaffected_pairs}[phase]
        primary = self._order(population, phase, i)
        attrs = [primary]
        links = ()
        goals = (0,)
        if phase == "composition":
            # Previously seen local object procedures, in unseen causal
            # topologies. Three recipes are always necessary; the diamond
            # requires four. These are instructions for the simulator only.
            topology = i%4
            extra = 3 if topology==3 else 2
            attrs.extend(rng.sample([p for p in self.source_pairs if p!=primary],extra))
            if topology==0:
                links,goals=((0,1),(1,2)),(2,)
            elif topology==1:
                links,goals=((0,1),(0,2)),(1,2)
            elif topology==2:
                links,goals=((0,2),(1,2)),(2,)
            else:
                links,goals=((0,1),(0,2),(1,3),(2,3)),(3,)
        elif phase=="source" and (i+i//20)%4==3:
            other=rng.choice([p for p in self.source_pairs if p!=primary])
            attrs.append(other)
            links=((1,0),)
        elif rng.randrange(2) or phase!="source":
            decoys = self.unaffected_pairs if phase=="retention" else self.source_pairs
            attrs.append(rng.choice([p for p in decoys if p!=primary]))

        permutation = list(range(len(attrs)))
        rng.shuffle(permutation)
        address = {old:new for new,old in enumerate(permutation)}
        visible = tuple(attrs[old] for old in permutation)
        wires = tuple(sorted((address[a],address[b]) for a,b in links))
        targets = tuple(sorted(address[g] for g in goals))
        task=Task(visible,wires,targets)
        changed = phase in ("change","retention")
        return Episode(task,tuple(0 for _ in visible),tuple(self.commands(pair,changed) for pair in visible))


def oracle_distance(episode):
    """Closed-form remaining primitive cost for the monotone private simulator."""
    task, state = episode.task, episode.state
    required = {g for g in task.goals if state[g]<3}
    while True:
        previous = len(required)
        required.update(a for a,b in task.links if b in required and state[a]<3)
        if len(required) == previous:
            return sum(3-state[i] for i in required)


def oracle_plan(episode):
    """Independent BFS over advancing presses. All omitted self-loops cost one."""
    task, start = episode.task, episode.state
    queue = deque([start])
    back = {start:None}
    parents = [tuple(a for a,b in task.links if b==i) for i in range(len(start))]
    while queue:
        state = queue.popleft()
        if goal_reached(task,state):
            plan=[]
            while back[state] is not None:
                state,action=back[state]
                plan.append(action)
            return tuple(reversed(plan))
        for index,dial in enumerate(state):
            if dial==3 or (dial==2 and any(state[j]<3 for j in parents[index])):
                continue
            successor = list(state)
            successor[index] += 1
            successor = tuple(successor)
            if successor not in back:
                back[successor]=(state,(index,episode.buttons[index][dial]))
                queue.append(successor)
    raise ValueError("Unsolvable work order")
