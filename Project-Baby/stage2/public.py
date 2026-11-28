"""The scheduler's full task input. One paid probe and one route per job."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Option:
    badge: str
    fee: float


@dataclass(frozen=True)
class Task:
    options: tuple[Option, ...]
    probe_fee: float
    reward: float
