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

# v1.5 "soft tick" caps. These are additive-only ceilings, never decay floors.
# `session_warmth` is a small ephemeral, per-session accumulator (0..10) that is
# re-initialised to 0 on SESSION_START (a fresh-session init, never a decay).
# `presence` is a lifetime, strictly monotonic count of accumulated soft-tick
# units -- a large sanity ceiling only (it never resets, never decrements). The
# rolling narrative `log` is a bounded flavor-only buffer.
SESSION_WARMTH_CAP = 10
PRESENCE_CAP = 100000
LOG_CAP = 5

# v1.8 U-B: the forward-only keepsake catalog lives in composite.py (the pure
# discovery home), but model.py must not import it -- composite.py already
# imports FROM model.py (STAGES), so a model->composite import would be
# circular. KEEPSAKES_CAP is instead a plain, hand-kept constant, exactly
# len(composite.KEEPSAKES); composite.py imports this constant back and
# asserts its catalog matches it at import time, so the two can never drift
# silently. `keepsakes` validation checks SHAPE only (a within-cap list of
# strings), exactly like the `log` branch -- catalog membership is enforced
# by the append path (transition.py) and the invariant sweep, not here.
KEEPSAKES_CAP = 8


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
        "session_warmth": 0,  # ephemeral per-session accumulator (0..cap); resets at session start
        "presence": 0,        # lifetime, strictly monotonic soft-tick count (never resets)
        "last_observed_at": None,  # epoch int stamped at an entrypoint; consumed only as scalar elapsed
        "log": [],            # bounded, flavor-only rolling narrative buffer (never a ledger)
        "adult_form": None,   # v1.7: crystallized adult persona id, forward-only (or None)
        "scene": None,        # v1.7: standing transition-scene marker id (or None)
        "keepsakes": [],      # v1.8 U-B: append-only, deduped, catalog-bounded discovery ids
        "ambient": None,      # v1.8 U-C: most-recent autonomous idle moment id, set only by tick (or None)
        "goal": None,         # v1.8 U-D: player-authored intention, an inert passenger (or None)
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
#
# The v1.5 ambient fields (`session_warmth`, `presence`, `last_observed_at`,
# `log`) follow the SAME discipline and MUST stay optional: requiring any of
# them would make validate() reject every pre-v1.5 state.json and reset the pet
# to egg -- the exact harm this project bans. They are backfilled on load.
#
# The v1.7 fields (`adult_form`, `scene`) follow the SAME discipline too:
# `adult_form` is forward-only (like `stage`) rather than write-once (a base
# persona may deepen exactly once into `bonded`, never regress); `scene` is a
# nullable standing marker (like `wish`/`equipped`). Neither may EVER become
# `_REQUIRED` -- that would reject every pre-v1.7 state.json and reset an
# existing pet to egg.
#
# The v1.8 fields follow the SAME discipline too, and none may EVER become
# `_REQUIRED`: `keepsakes` is an append-only, deduped, catalog-bounded list
# (like `cosmetics`/`log`); `ambient` is a nullable standing marker (like
# `scene`); `goal` is a nullable free-text passenger the pure engine never
# reads (like `wish`, but never fulfilled/cleared by the engine itself).
_OPTIONAL = frozenset(
    {"last_event", "wish", "evolved", "first_seen", "equipped",
     "session_warmth", "presence", "last_observed_at", "log",
     "adult_form", "scene", "keepsakes", "ambient", "goal"}
)

# v1.5 ambient counters, each with an inclusive (floor, cap). When present they
# must be a plain int inside range -- this closes the "optional fields are
# unvalidated" gap so a corrupt/hostile ambient value is rejected, not silently
# trusted. `presence` never decreases; `session_warmth` only ever drops via the
# fresh-session reset in transition, never with elapsed.
_AMBIENT = {
    "session_warmth": (0, SESSION_WARMTH_CAP),
    "presence": (0, PRESENCE_CAP),
}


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

    # v1.5 ambient cap/floor group. Optional, but when present must be a plain
    # int inside [floor, cap] -- never a bool, never out of range. This is the
    # structural guarantee that no ambient field can hold a decay/overflow value.
    for key, (floor, cap) in _AMBIENT.items():
        if key in state:
            value = state[key]
            if not isinstance(value, int) or isinstance(value, bool) or value < floor or value > cap:
                raise InvalidState(f"{key} must be int in [{floor},{cap}], got {value!r}")

    if "last_observed_at" in state and state["last_observed_at"] is not None:
        stamp = state["last_observed_at"]
        if not isinstance(stamp, int) or isinstance(stamp, bool) or stamp < 0:
            raise InvalidState(
                f"last_observed_at must be a non-negative int epoch or None, got {stamp!r}"
            )

    if "log" in state:
        log = state["log"]
        if not isinstance(log, list) or len(log) > LOG_CAP or not all(isinstance(x, str) for x in log):
            raise InvalidState("log must be a list of at most LOG_CAP strings")

    # v1.7 Identity: `adult_form` is a crystallized persona id, forward-only
    # (never write-once-strict -- it may deepen once into "bonded", never
    # regress). Optional, but when present must be a str or None -- never a
    # bool/int/other type. No _AMBIENT entry: it is not a bounded int.
    if "adult_form" in state and state["adult_form"] is not None:
        adult_form = state["adult_form"]
        if not isinstance(adult_form, str):
            raise InvalidState(f"adult_form must be a str or None, got {adult_form!r}")

    # v1.7 Ritual: `scene` is a nullable standing marker -- same discipline as
    # `wish`/`equipped`, not a counter, so no _AMBIENT entry.
    if "scene" in state and state["scene"] is not None:
        scene = state["scene"]
        if not isinstance(scene, str):
            raise InvalidState(f"scene must be a str or None, got {scene!r}")

    # v1.8 U-B: `keepsakes` mirrors the `log` branch exactly -- SHAPE only (a
    # list of at most KEEPSAKES_CAP strings). Catalog membership is enforced
    # by the append path (transition.py) and the invariant sweep, never here.
    if "keepsakes" in state:
        keepsakes = state["keepsakes"]
        if (
            not isinstance(keepsakes, list)
            or len(keepsakes) > KEEPSAKES_CAP
            or not all(isinstance(x, str) for x in keepsakes)
        ):
            raise InvalidState("keepsakes must be a list of at most KEEPSAKES_CAP strings")

    # v1.8 U-C: `ambient` is a nullable standing marker -- same discipline as
    # `scene`/`adult_form`, not a counter, so no _AMBIENT entry. Only `tick`
    # ever sets it (and only when a real elapsed gap credits >=1 unit).
    if "ambient" in state and state["ambient"] is not None:
        ambient = state["ambient"]
        if not isinstance(ambient, str):
            raise InvalidState(f"ambient must be a str or None, got {ambient!r}")

    # v1.8 U-D: `goal` is a nullable free-text passenger -- same discipline
    # as `scene`/`ambient`, not a counter, so no _AMBIENT entry. The pure
    # engine (transition/tick/score_mood) never reads it; only the explicit
    # `/lar.goal` verb ever writes it.
    if "goal" in state and state["goal"] is not None:
        goal = state["goal"]
        if not isinstance(goal, str):
            raise InvalidState(f"goal must be a str or None, got {goal!r}")
