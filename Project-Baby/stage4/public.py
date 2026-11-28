"""The work order and goal predicate visible to every Stage IV policy.

Station positions are addresses within exactly one episode. Markings are visible
physical attributes. A directed wire is visible; the learner is not given its
effect on primitive button presses. All dials and every press outcome are visible.
"""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Task:
    attrs: tuple[tuple[int, int], ...]
    links: tuple[tuple[int, int], ...]
    goals: tuple[int, ...]


def goal_reached(task, state):
    return all(state[station] == 3 for station in task.goals)
