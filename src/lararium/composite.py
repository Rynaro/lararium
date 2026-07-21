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
from .model import KEEPSAKES_CAP, STAGES

# Identity: who the pet is becoming -- by `stage`, then by the adult
# persona/variant once grown up.
#
# v1.8 U-A: "focused" is added for the new "artisan" persona -- a calm,
# positive word, distinct from every existing member. Zero new mechanic: it
# is purely a richer label in the same fixed vocabulary tuple.
STANCES = ("settling", "growing", "steady", "spirited", "focused", "bonded")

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
#
# v1.8 U-A: "artisan" is a new persona -- a long, MATCHED history of wins and
# sessions (milestones == sessions, both well past the default zone). It is
# carved entirely out of the pre-v1.8 fallthrough-to-"steady" zone (inserted
# as the last check before the final `return "steady"`), so it cannot ever
# preempt the existing bonded/highflyer/nightowl branches above it.
_VARIANT_STANCE = {
    "highflyer": "spirited",
    "nightowl": "steady",
    "bonded": "bonded",
    "steady": "steady",
    "artisan": "focused",
}

# A lifetime `presence` signal well beyond a single warm session -- the
# roadmap-deferred "presence-heavy" nightowl tuning (docs/roadmap.md:81,142),
# folded in WITHOUT adding a new field.
_NIGHTOWL_PRESENCE = 20

# v1.8 U-A: the floor at which a MATCHED milestones/sessions history reads as
# "artisan" rather than the default "steady" -- deliberately high so the
# existing steady fixtures (e.g. milestones=1, sessions=1) are untouched and
# the reveal stays rare/special (OPEN-3).
_ARTISAN_MATCHED_MIN = 6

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
    # v1.8 U-A: a long, matched history of wins and sessions reads as a
    # patient, careful "artisan" -- inserted last, so it only ever claims
    # the zone that would otherwise fall through to the default "steady".
    if milestones == sessions and milestones >= _ARTISAN_MATCHED_MIN:
        return "artisan"
    return "steady"


# --- v1.8 U-B: keepsakes (forward-only discovery) --------------------------
#
# A fixed, small catalog of little "found things", each keyed to *how you
# work* by a threshold over a single MONOTONIC counter (or a forward-only
# field: `stage`/`adult_form`). Every gate below reads a field that is
# structurally proven to never decrease/revert (NoDecayNoDeath /
# IdentityCrystallizes), so `eligible_keepsakes` is itself monotonic in the
# state's evolution -- the structural proof that transition's forward-only
# union (transition.py) can only ever grow, with no explicit "never remove"
# code path needed anywhere.
KEEPSAKES = {
    "first_light": {"glyph": "🌅", "blurb": "the first quiet morning together"},
    "close_company": {"glyph": "🧸", "blurb": "the quiet comfort of close company"},
    "steady_hand": {"glyph": "🔧", "blurb": "a knack for getting things working"},
    "night_watch": {"glyph": "🕯", "blurb": "a small lamp lit through many late stretches"},
    "old_friend": {"glyph": "📖", "blurb": "a long, familiar story between the two of you"},
    "many_wins": {"glyph": "🏺", "blurb": "a shelf quietly filling with little victories"},
    "grown_up": {"glyph": "🌱", "blurb": "the day Lar first stood grown"},
    "deep_bond": {"glyph": "💫", "blurb": "the rare, deep kind of bonded quiet"},
}
assert len(KEEPSAKES) == KEEPSAKES_CAP, "KEEPSAKES must match model.KEEPSAKES_CAP exactly"

_NIGHT_WATCH_PRESENCE = 50
_OLD_FRIEND_SESSIONS = 10
_MANY_WINS_MILESTONES = 20

# Every gate is a threshold over a monotonic counter, or an equality check on
# a forward-only field -- never on `cosmetics`/`equipped` (keepsakes-immunity
# to cosmetics mirrors adult_variant's own cosmetics-immunity, AC-A-3/AC-B-7).
_KEEPSAKE_GATES = {
    "first_light": lambda s: _coerce_int(s.get("sessions")) >= 1,
    "close_company": lambda s: _coerce_int(s.get("bond")) >= 25,
    "steady_hand": lambda s: _coerce_int(s.get("milestones")) >= 5,
    "night_watch": lambda s: _coerce_int(s.get("presence")) >= _NIGHT_WATCH_PRESENCE,
    "old_friend": lambda s: _coerce_int(s.get("sessions")) >= _OLD_FRIEND_SESSIONS,
    "many_wins": lambda s: _coerce_int(s.get("milestones")) >= _MANY_WINS_MILESTONES,
    "grown_up": lambda s: s.get("stage") == "adult",
    "deep_bond": lambda s: s.get("adult_form") == "bonded",
}


def eligible_keepsakes(state) -> frozenset:
    """The keepsake ids this state's monotonic/forward-only counters have
    earned so far. PURE, hostile-safe -- never raises, degrades a malformed
    or non-dict state to the empty set rather than erroring.
    """
    state = state if isinstance(state, dict) else {}
    return frozenset(kid for kid, gate in _KEEPSAKE_GATES.items() if gate(state))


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
