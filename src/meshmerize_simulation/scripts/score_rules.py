"""Literal scoring arithmetic from the supplied 2026–27 problem statement.

Trajectory, shortest-route and match-budget checks belong to the referee.
Do not silently clamp a negative dry-time bonus: the provided C formula has
no floor. Organizer clarification can change that policy in a later revision.
"""
import math


def score_components(checkpoints, dry_time, actual_time, shortest, led, penalty=0.0):
    if checkpoints < 0 or not math.isfinite(penalty) or penalty < 0:
        raise ValueError('Invalid checkpoint count or penalty')
    for value in (dry_time, actual_time):
        if value is not None and (not math.isfinite(value) or value < 0):
            raise ValueError('Invalid completion time')
    shortest = bool(shortest and actual_time is not None)
    components = dict(A=25*checkpoints, B=30 if dry_time is not None else 0,
                      C=180-dry_time if dry_time is not None else 0,
                      S=30 if shortest else 0,
                      L=5 if led and (dry_time is not None or actual_time is not None) else 0,
                      T=150-actual_time if shortest else 0, P=penalty)
    components['total'] = sum(components[key] for key in ('A','B','C','S','L','T'))-penalty
    return components
