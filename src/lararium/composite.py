"""The composite-state substrate: a pure, read-only reading of *who the pet is
and how this session feels*, derived only from existing state.

Sibling of :mod:`lararium.tick` -- mirrors how ``tick`` is a sibling of
``transition`` (tick.py:1-6): PURE (no clock, no randomness, no I/O), never
raises, never mutates its input. It is surfaced ONLY through pull surfaces
(``render.checkin`` / ``render.scene``), NEVER in ``render.statusline`` -- the
critical status row stays terse.

Structural safety guarantee: ``derive`` is never threaded into
``transition.score_mood``. The pinned comfort early-return
(transition.py:149-150) is untouched by construction -- composite adds no
weight, no signal, nothing that could reach a win/setback reaction.

Every label below is drawn from a small, FIXED, module-level vocabulary tuple
-- never a number, never a count, never a "behind" state. A hostile or
malformed state degrades to the calmest label in each vocabulary rather than
raising.
"""

from __future__ import annotations

from . import events as E
from .model import STAGES

# Identity: who the pet is becoming -- by `stage`, then by the adult
# persona/variant once grown up.
STANCES = ("settling", "growing", "steady", "spirited", "bonded")

# Session rhythm -- reads `session_warmth` (reuses the `_warm_mood` buckets:
# <=2 / <=5 / <=8 / 9+, transition.py:104-110).
FOCI = ("fresh", "warming", "settled", "deep")

# Freshness -- reads `last_event`.
CURIOSITIES = ("wondering", "attentive", "content", "restful")

# Coarse relationship warmth -- reads `bond`, NEVER a number.
AFFINITIES = ("acquainted", "companionable", "close", "inseparable")

# Life stages that read as "just settling in" vs. "actively growing", sourced
# from the single stage-ordering source of truth (model.STAGES) rather than a
# second hardcoded list.
_SETTLING_STAGES = STAGES[:2]     # egg, baby
_GROWING_STAGES = STAGES[2:4]     # child, teen

# The adult persona/variant a pet's counters currently point toward, mapped to
# a STANCES label. Every _ADULT_VARIANTS-style key below must resolve to a
# member of STANCES.
_VARIANT_STANCE = {
    "highflyer": "spirited",
    "nightowl": "steady",
    "bonded": "bonded",
    "steady": "steady",
}

# A lifetime `presence` signal well beyond a single warm session -- the
# roadmap-deferred "presence-heavy" nightowl tuning (docs/roadmap.md:81,142),
# folded in WITHOUT adding a new field.
_NIGHTOWL_PRESENCE = 20

# `last_event` buckets for CURIOSITIES.
_ATTENTIVE_EVENTS = (E.WIN, E.LONG_RUN)
_CONTENT_EVENTS = (E.FEED, E.PLAY, E.PET)


def _coerce_int(value, default: int = 0) -> int:
    """Hostile-safe int coercion: None/NaN/inf/string/bool-safe, never raises."""
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def adult_variant(state) -> str:
    """The adult persona a pet's counters currently point toward.

    PURE, defensive, hostile-safe -- never raises. Reads ONLY
    stage/bond/milestones/sessions/presence -- never `cosmetics`/`equipped` --
    so cosmetics-immunity holds (a decked vs. plain pet crystallize
    identically). This is the canonical home for the persona logic; S2
    re-points ``render._adult_variant_key`` at this function.
    """
    state = state if isinstance(state, dict) else {}
    milestones = _coerce_int(state.get("milestones"))
    sessions = _coerce_int(state.get("sessions"))
    bond = _coerce_int(state.get("bond"))
    presence = _coerce_int(state.get("presence"))

    if bond >= 80 and milestones and sessions:
        return "bonded"
    if milestones >= (sessions + 1) * 2:
        return "highflyer"
    if sessions > milestones or presence >= _NIGHTOWL_PRESENCE:
        return "nightowl"
    return "steady"


def _stance(state) -> str:
    stage = state.get("stage")
    if stage == "adult":
        return _VARIANT_STANCE.get(adult_variant(state), "steady")
    if stage in _GROWING_STAGES:
        return "growing"
    return "settling"   # egg / baby / unknown stage -> the calmest, earliest label


def _focus(state) -> str:
    warmth = _coerce_int(state.get("session_warmth"))
    if warmth <= 2:
        return "fresh"
    if warmth <= 5:
        return "warming"
    if warmth <= 8:
        return "settled"
    return "deep"


def _curiosity(state) -> str:
    last_event = state.get("last_event")
    if last_event == E.SESSION_START:
        return "wondering"
    if last_event in _ATTENTIVE_EVENTS:
        return "attentive"
    if last_event in _CONTENT_EVENTS:
        return "content"
    return "restful"


def _affinity(state) -> str:
    bond = _coerce_int(state.get("bond"))
    if bond < 10:
        return "acquainted"
    if bond < 25:
        return "companionable"
    if bond < 50:
        return "close"
    return "inseparable"


def derive(state) -> dict:
    """Read the pet's lived state and say, qualitatively, who it is and how
    this session feels.

    ``derive(state) -> {stance, focus, curiosity, affinity, ritual_available}``.
    PURE (no clock/random/I/O); defensive `.get()` reads throughout degrade a
    malformed/hostile/non-dict state to the calmest label in every vocabulary
    rather than raising. NEVER threaded into `score_mood` -- the pinned
    comfort early-return is untouched by construction.
    """
    state = state if isinstance(state, dict) else {}
    return {
        "stance": _stance(state),
        "focus": _focus(state),
        "curiosity": _curiosity(state),
        "affinity": _affinity(state),
        "ritual_available": bool(state.get("scene")),
    }
