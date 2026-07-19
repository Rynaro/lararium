"""Life-stage growth. Strictly forward: a pet never regresses and never dies.

Growth is a gift of time and small wins shared with you. It cannot be lost,
stunted, or reversed by inattention -- there is no failure path. Which adult
form a pet becomes is a gentle surprise (a later phase); here we only advance
the stage as the bond deepens.
"""

from __future__ import annotations

from .model import STAGES, stage_index

# Cumulative ``bond`` required to reach each stage. Forgiving and front-loaded,
# so the early "reveal" moments arrive quickly and later ones are savoured.
BOND_THRESHOLDS = {
    "egg": 0,
    "baby": 3,
    "child": 10,
    "teen": 25,
    "adult": 50,
}


def stage_for_bond(bond: int) -> str:
    """The furthest stage a given bond entitles the pet to (monotonic in bond)."""
    reached = STAGES[0]
    for stage in STAGES:
        if bond >= BOND_THRESHOLDS[stage]:
            reached = stage
    return reached


def apply_growth(state: dict) -> dict:
    """Advance ``stage`` if the bond has earned it. Never regress.

    Defensive on purpose: even if some future bug lowered ``bond``, the stage
    still cannot move backward -- the pet does not un-grow.
    """
    target = stage_for_bond(state["bond"])
    if stage_index(target) > stage_index(state["stage"]):
        state["stage"] = target
    return state
