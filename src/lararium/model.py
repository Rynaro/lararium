"""Core data model for the Lararium companion state.

Design invariants enforced *structurally* here (see docs/knowledge-base.md §1-2):

* There is no field that can represent harm, sickness, hunger, or death.
  The pet cannot die or decay because no such state exists to move into.
* ``bond`` and life ``stage`` only ever advance (enforced in transition.py /
  growth.py and proven in tests/test_invariants.py).
* ``mood`` is drawn from a set that contains only calm / positive / comforting
  states -- never a punishing, disappointed, or suffering one.
"""

from __future__ import annotations

SCHEMA_VERSION = 1

# Life stages, in order. A pet only ever moves forward through these.
STAGES = ("egg", "baby", "child", "teen", "adult")

# The complete mood vocabulary. Note what is deliberately ABSENT: there is no
# "sick", "sad", "neglected", "angry", "hungry", or "dying" mood. The bleakest
# mood available is "reassuring" -- the companion steadying *you* after a
# setback, never the companion suffering itself.
MOODS = (
    "calm",        # default resting presence
    "content",     # gently pleased
    "happy",       # a good little moment
    "curious",     # session start / fresh context
    "cozy",        # keeping you company through a wait
    "sleepy",      # low-key idle flavour (never a demand)
    "cheering",    # celebrating a win with you
    "reassuring",  # steady company right after a setback
)

# Keys that must NEVER appear in a Lararium state. Their absence is the
# structural guarantee that the pet cannot be harmed. Asserted in the invariant
# tests so a future edit that reintroduces a decay/death concept fails loudly.
FORBIDDEN_KEYS = frozenset(
    {"health", "hp", "alive", "dead", "sick", "sickness", "hunger",
     "starving", "neglect", "care_mistakes", "decay", "dying"}
)

DEFAULT_MOOD = "calm"
DEFAULT_NAME = "Lar"  # a nod to the Lares, the small gods of the household


def default_state(name: str = DEFAULT_NAME) -> dict:
    """A fresh pet: an egg, calm, with everything to grow into and nothing to lose."""
    return {
        "schema_version": SCHEMA_VERSION,
        "name": name,
        "stage": STAGES[0],   # egg
        "mood": DEFAULT_MOOD,
        "bond": 0,            # monotonic -- only ever grows
        "points": 0,          # cosmetic currency (spendable, floored at 0)
        "cosmetics": [],      # owned purely-decorative items
        "milestones": 0,      # cumulative celebrated wins (monotonic)
        "sessions": 0,        # cumulative sessions shared (monotonic)
        "last_event": None,   # label of the most recent event (for display)
        "wish": None,         # a gentle, never-decaying invitation (or None)
        "evolved": False,     # transient: True only on the event that grew a stage
        "first_seen": None,   # write-once ISO-8601 "together since" date (optional)
        "equipped": None,     # optional owned-cosmetic id shown decoratively (or None)
    }


def stage_index(stage: str) -> int:
    return STAGES.index(stage)


class InvalidState(ValueError):
    """Raised when a state dict is not a well-formed, *safe* pet."""


# Fields that must be present and be non-negative integers.
_COUNTERS = ("bond", "points", "milestones", "sessions")
_REQUIRED = frozenset(
    {"schema_version", "name", "stage", "mood", "bond", "points",
     "cosmetics", "milestones", "sessions"}
)

# Fields that MAY be absent on an older state.json (additive, backward-compat).
# A state missing these keys is still valid; storage.load() backfills them.
# `first_seen` in particular MUST stay optional here -- adding it to
# `_REQUIRED` would make validate() reject every pre-Phase-4 file and reset an
# existing pet to egg, which is exactly the harm this field must never cause.
# `equipped` (s3, the cosmetic shop) follows the exact same discipline: a
# purely decorative, optional pointer at an owned cosmetic id, never required,
# so a pre-s3 state.json still validates and backfills cleanly.
_OPTIONAL = frozenset({"last_event", "wish", "evolved", "first_seen", "equipped"})


def validate(state) -> None:
    """Raise :class:`InvalidState` unless ``state`` is a well-formed, safe pet."""
    if not isinstance(state, dict):
        raise InvalidState("state must be a dict")

    missing = _REQUIRED - state.keys()
    if missing:
        raise InvalidState(f"missing keys: {sorted(missing)}")

    forbidden = FORBIDDEN_KEYS & state.keys()
    if forbidden:
        raise InvalidState(f"forbidden harm keys present: {sorted(forbidden)}")

    if state["stage"] not in STAGES:
        raise InvalidState(f"unknown stage: {state['stage']!r}")
    if state["mood"] not in MOODS:
        raise InvalidState(f"unknown mood: {state['mood']!r}")

    for key in _COUNTERS:
        value = state[key]
        # bool is a subclass of int -- exclude it explicitly.
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise InvalidState(f"{key} must be a non-negative int, got {value!r}")

    if not isinstance(state["cosmetics"], list):
        raise InvalidState("cosmetics must be a list")
