"""Optimistic information bound for identifying every eligible three-state rule."""
import json
import math
from collections import Counter
from pathlib import Path

from stage4.history_learner import bank, words
from stage7.world import exclusions

def bound():
    total=int((bank()[2] == 3).sum())
    # Giving the learner all exclusion information and the two other distinct
    # rules in its world can only make identification easier.
    eligible=total-len(exclusions())-2
    information=math.log2(eligible)
    remaining=information
    total_cost=0.0
    capacities=Counter(len(w)+1 for w in words(4))
    used={}
    for cost,capacity in sorted(capacities.items()):
        bits=min(remaining,capacity)
        total_cost += bits*cost
        used[cost]=bits
        remaining-=bits
        if remaining<=0:
            break
    if remaining>0:
        raise ValueError("Menu cannot theoretically provide enough bits")
    return dict(three_state_rules=total,excluded_known_rules=len(exclusions()),
        free_peer_exclusions=2,eligible_rules=eligible,entropy_bits=information,
        optimistic_minimum_mean_actions=total_cost,cheapest_query_capacities=dict(capacities),
        hypothetical_full_bit_queries=used,
        assumptions="Uniform minimal three-state rule; identify the exact rule with zero error; learner is granted free knowledge of excluded and peer rules. Every distinct query reveals at most one bit, and every button/read has its registered cost. This lower bound does not apply to approximate prediction, goal-only success, or prior distributions concentrated on fewer rules.")

if __name__ == "__main__":
    print(json.dumps(bound(),indent=2))
