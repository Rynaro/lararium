"""Lararium -- a guilt-free tamagotchi-like companion for Claude Code.

This package is the pure, dependency-free state engine: the part that decides
how the pet feels and grows, with "no decay / no death" enforced in code. It has
no knowledge of the Claude Code harness -- statusline and hook glue live
elsewhere and call into ``transition`` / ``load`` / ``save``.
"""

from __future__ import annotations

from . import composite, cosmetics, events
from .growth import BOND_THRESHOLDS, stage_for_bond
from .model import (
    MOODS,
    SCHEMA_VERSION,
    STAGES,
    InvalidState,
    default_state,
    validate,
)
from .storage import DEFAULT_PATH, load, save
from .transition import transition

__version__ = "0.0.1"

__all__ = [
    "SCHEMA_VERSION",
    "STAGES",
    "MOODS",
    "default_state",
    "validate",
    "InvalidState",
    "transition",
    "stage_for_bond",
    "BOND_THRESHOLDS",
    "load",
    "save",
    "DEFAULT_PATH",
    "events",
    "cosmetics",
    "composite",
    "__version__",
]
