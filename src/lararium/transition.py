"""The pure heart of Lararium: ``(state, event) -> new state``.

Purity & safety guarantees (all proven in tests/test_invariants.py):

* No time, no randomness, no I/O -- fully deterministic and unit-testable.
* ``bond``, ``milestones``, ``sessions`` and life ``stage`` are MONOTONIC:
  no event can ever decrease them. This is what makes "no decay / no neglect"
  true *in code*, not merely intended.
* ``points`` is the only reducible field, and only via an explicit ``SPEND``
  event (a cosmetic purchase), floored at 0. Spending is user-initiated joy,
  not decay. ``SPEND`` is a no-op (points and ``cosmetics`` both unchanged)
  when the item is unaffordable or already owned -- never a debt, never a
  silent double-charge.
* ``EQUIP`` only ever points the optional ``equipped`` field at an item
  already present in ``cosmetics``; it is purely decorative and never
  touches ``bond``, ``points``, ``milestones``, ``sessions``, or ``stage``.
* The pet has no health/alive field, so no event can make it sick or kill it.
* Unknown or malformed events are a safe no-op that settles mood to ``calm`` --
  they never raise and never harm the pet. A companion must not break the user.
* The input state is never mutated; a new state is returned.
"""

from __future__ import annotations

import copy
import datetime

from . import composite
from . import events as E
from .growth import apply_growth
from .model import LOG_CAP, MOODS, SESSION_WARMTH_CAP, validate

# Points granted for positive moments (never negative).
_POINTS = {E.WIN: 3, E.FEED: 1, E.PLAY: 2}

# Bond growth per event (never negative). A SETBACK still grows the bond a
# little: weathering a hard moment together deepens it -- it is never punished.
_BOND = {
    E.SESSION_START: 1,
    E.WIN: 2,
    E.SETBACK: 1,
    E.LONG_RUN: 1,
    E.PET: 1,
    E.FEED: 1,
    E.PLAY: 1,
}

# v1.7 Ritual: a standing transition-scene marker set at existing session
# boundary seams ONLY -- no new hook, no new event const. Refreshed each
# boundary; standing otherwise; never decremented, never a count. Read by
# render.scene()/action.do("scene") -- a pure pull, never auto-pushed.
_SCENES = {
    E.SESSION_START: "arrival",
    E.IDLE: "farewell",
    E.LONG_RUN: "vigil",
}


def _clock() -> str:
    """The ONLY wall-clock seam in the pure core, and only for a one-time,
    write-once stamp (``first_seen``) -- never a decay tick. It is an explicit,
    named, monkeypatchable function (not a bare ``datetime.now()`` buried in
    the transition body) so a test can hold the date fixed if it needs to;
    callers may also bypass the clock entirely via ``event["today"]``.
    """
    return datetime.date.today().isoformat()


# The canonical base mood per event -- kept as the reference table the v1.5
# blended `score_mood` builds on (see `_BASE_MOOD`). Every value is in
# model.MOODS; none is harmful. Ambient/unknown events settle to "calm".
_MOOD = {
    E.SESSION_START: "curious",
    E.LONG_RUN: "cozy",
    E.WIN: "cheering",
    E.SETBACK: "reassuring",
    E.PET: "content",
    E.FEED: "happy",
    E.PLAY: "happy",
    E.IDLE: "calm",
}

# --- v1.5 S2: the blended mood scorer -------------------------------------
#
# A weighted argmax over model.MOODS so the calm/idle expression reads as a
# companion, not a lookup table -- while the two comfort-critical moods stay
# PINNED (a win always cheers, a setback always reassures) so the scorer's
# blast radius never reaches them. Pure: no clock, no randomness, no I/O.
_W_EVENT = 3   # the event's own base mood is the strongest single pull
_W_WARM = 2    # the ephemeral session warmth
_W_CTX = 1     # the (optional) context-window fullness
_W_HIST = 1    # a gentle afterglow from the previous event

# The base mood each event pulls toward. IDLE / unknown / EQUIP / a no-op SPEND
# deliberately have NO entry -> they are fully ambient-driven (this is exactly
# where the mapping stops being trivially learnable).
_BASE_MOOD = {
    E.SESSION_START: "curious",
    E.LONG_RUN: "cozy",
    E.PET: "content",
    E.FEED: "happy",
    E.PLAY: "happy",
}

# Comfort moods that must never be blended away (a P0 "feeling heard" guarantee).
_PINNED = {E.WIN: "cheering", E.SETBACK: "reassuring"}


def _warm_mood(warmth: int) -> str:
    """The single mood a given session_warmth (0..cap) leans toward.

    Rising warmth walks calm -> content -> cozy -> sleepy; the top bucket is the
    only path that activates the otherwise-orphan ``sleepy`` mood.
    """
    if warmth <= 2:
        return "calm"
    if warmth <= 5:
        return "content"
    if warmth <= 8:
        return "cozy"
    return "sleepy"


def _coerce_pct(pct):
    """A hostile-safe read of an optional context percentage.

    ``None`` / non-numeric / ``NaN`` / infinite all collapse to ``None`` ("no
    signal") so the scorer degrades gracefully and never raises -- S2 is fully
    functional before S4 ever wires a real value.
    """
    try:
        value = float(pct)
    except (TypeError, ValueError):
        return None
    if value != value or value in (float("inf"), float("-inf")):  # NaN / +-inf
        return None
    return value


def _clamp_warmth(warmth) -> int:
    try:
        warmth = int(warmth)
    except (TypeError, ValueError):
        return 0
    if warmth < 0:
        return 0
    return min(warmth, SESSION_WARMTH_CAP)


def score_mood(state, event) -> str:
    """Pick the pet's next mood: pinned for comfort events, blended otherwise.

    Pure; the return value is ALWAYS a member of model.MOODS and never a harmful
    mood. Ties resolve to the earliest mood in MOODS declaration order. Reads
    ``state["last_event"]``, which at call time still holds the PRIOR event
    (transition sets the new one only after the mood is chosen) -- so history is
    genuine recency, not the event we are reacting to right now.
    """
    etype = event.get("type") if isinstance(event, dict) else None
    if etype in _PINNED:
        return _PINNED[etype]

    pct = _coerce_pct(event.get("context_pct") if isinstance(event, dict) else None)
    warm_bucket = _warm_mood(_clamp_warmth(state.get("session_warmth", 0) or 0))
    last_event = state.get("last_event")
    base = _BASE_MOOD.get(etype)   # may be None -> fully ambient-driven

    best, best_score = MOODS[0], None
    for mood in MOODS:
        score = 0
        if base is not None and mood == base:
            score += _W_EVENT
        if mood == warm_bucket:
            score += _W_WARM
        if pct is not None:
            if pct >= 75 and mood in ("cozy", "sleepy"):
                score += _W_CTX          # winding down: cozy/sleepy
            elif 40 <= pct < 75 and mood == "content":
                score += _W_CTX
            elif pct < 40 and mood == "curious":
                score += _W_CTX          # fresh context
        if last_event == E.WIN and mood == "happy":
            score += _W_HIST             # afterglow of a win
        elif last_event in (E.FEED, E.PLAY, E.PET) and mood == "content":
            score += _W_HIST
        # Strict '>' keeps the earliest MOODS-order mood on a tie.
        if best_score is None or score > best_score:
            best, best_score = mood, score
    return best


# --- v1.5 S3: the bounded, flavor-only narrative log -----------------------
#
# A small rolling buffer of fixed, warm phrases -- never a counter, never a
# timestamp, never a "you were away / you missed / you should" ledger. Only
# genuine shared "moments" append; ambient/no-op events do not, which keeps it
# both bounded and meaningful.
_LOG_LINE = {
    E.WIN: "cheered a win with you",
    E.SETBACK: "kept steady company through a rough patch",
    E.FEED: "shared a little snack",
    E.PLAY: "had a quick play",
    E.SESSION_START: "settled in for a new session",
}

# v1.8 U-B: the ONE fixed reveal line appended whenever a new keepsake is
# discovered -- never per-keepsake, never a count, always this exact phrase
# (banned-vocab-swept in tests/test_invariants.py::KeepsakesAreForwardOnly).
_KEEPSAKE_LOG_LINE = "found a little keepsake worth keeping"


def _append_log(log, line: str) -> list:
    """Roll ``line`` onto ``log``, keeping at most LOG_CAP entries (oldest drop)."""
    return (log or [])[-(LOG_CAP - 1):] + [line]


def transition(state: dict, event) -> dict:
    """Compute the next pet state. Pure, monotonic, and incapable of harm."""
    validate(state)                      # never operate on a corrupt pet
    new = copy.deepcopy(state)           # never mutate the caller's state

    etype = event.get("type") if isinstance(event, dict) else None

    # Monotonic, non-negative growth only.
    new["bond"] += _BOND.get(etype, 0)
    new["points"] += _POINTS.get(etype, 0)
    if etype == E.SESSION_START:
        new["sessions"] += 1
    if etype == E.WIN:
        new["milestones"] += 1

    # Write-once "together since" origin marker. Stamped ONLY on the very
    # first SESSION_START seen (first_seen still null); never touched again
    # by any later event -- this is a one-time origin stamp, not a tick, and
    # it must never overwrite an existing value (backfill-safe, no clock
    # pressure). The date comes from event["today"] if the caller supplied
    # one (fully pure/deterministic), else from the injectable `_clock()`.
    new.setdefault("first_seen", None)
    if etype == E.SESSION_START and new["first_seen"] is None:
        today = event.get("today") if isinstance(event, dict) else None
        new["first_seen"] = today if today else _clock()

    # A shop cosmetic the pet currently shows, if any (s3). Optional,
    # backfill-safe -- same discipline as `first_seen` above.
    new.setdefault("equipped", None)

    # v1.5 ambient fields, backfilled with the exact same discipline: an older
    # in-memory state that predates the soft tick simply gains them at their
    # neutral defaults. `presence` is NEVER reset here -- it is the lifetime,
    # monotonic clock; only `tick` ever grows it.
    new.setdefault("last_observed_at", None)
    new.setdefault("session_warmth", 0)
    new.setdefault("presence", 0)
    new.setdefault("log", [])

    # v1.7 fields, backfilled with the exact same discipline: an older
    # in-memory state that predates Identity/Ritual simply gains them at
    # their neutral default of None.
    new.setdefault("adult_form", None)
    new.setdefault("scene", None)

    # v1.8 U-B: `keepsakes` backfills with the exact same discipline -- an
    # older in-memory state that predates the discovery field simply gains
    # it at its neutral, empty default.
    new.setdefault("keepsakes", [])

    # v1.8 U-C: `ambient` backfills with the exact same discipline -- but
    # transition NEVER *sets* it, only backfills. `tick` owns the write,
    # exactly as `tick` owns `presence`.
    new.setdefault("ambient", None)

    # v1.8 U-D: `goal` is an INERT PASSENGER -- backfilled here and NEVER
    # read or written anywhere else in this function (or in tick.py /
    # score_mood). Only the explicit `/lar.goal` verb (action.py) ever sets
    # or clears it, via a direct state.json write that bypasses transition
    # entirely. This is the strongest possible form of red lines 5 + 6: the
    # pure engine is structurally incapable of coupling to a self-set goal.
    new.setdefault("goal", None)

    if etype == E.SPEND:
        # The one place points can go down -- an explicit, user-chosen
        # purchase. Guarded (the "BUY guard"): unaffordable OR already-owned
        # is a safe no-op -- points stay exactly as they were and the
        # cosmetic is never (re-)granted. No debt, no silent double-charge.
        cost = event.get("amount", 0)
        cost = int(cost) if isinstance(cost, (int, float)) and cost > 0 else 0
        item = event.get("item")
        already_owned = bool(item) and item in new["cosmetics"]
        if not already_owned and cost <= new["points"]:
            new["points"] -= cost
            if item:
                new["cosmetics"].append(item)
            new["mood"] = "happy"        # a purchase is a small delight
        else:
            new["mood"] = score_mood(new, event)  # no-op -> ambient/neutral, never a penalty
    elif etype == E.EQUIP:
        # Purely decorative: only ever points `equipped` at an item already
        # owned; never grants ownership and never touches points, bond,
        # milestones, sessions, or stage (proven in test_invariants.py ::
        # test_cosmetics_never_affect_growth, AC-SH-7).
        item = event.get("item")
        if item and item in new["cosmetics"]:
            new["equipped"] = item
        new["mood"] = score_mood(new, event)
    else:
        new["mood"] = score_mood(new, event)   # ambient-driven; unknown -> calm (safe)

    # A gentle, never-decaying invitation. Set once per session; fulfilled (and
    # only ever fulfilled -- never punished) by an optional feed/play. If it is
    # ignored forever, nothing bad happens: the pet stays exactly as well.
    new.setdefault("wish", None)
    if etype == E.SESSION_START:
        new["wish"] = "treat"
        # Fresh-session init (NOT a decay): session_warmth begins each session
        # at 0, in the very same breath the pet gets a fresh wish. It is never
        # surfaced as a number, never compared across sessions, and touches no
        # counter -- it reads exactly like a fresh session's fresh mood. The
        # lifetime `presence` clock is deliberately left untouched here.
        new["session_warmth"] = 0
    elif etype in (E.FEED, E.PLAY):
        new["wish"] = None

    # v1.7 Ritual: a small, warm scene *becomes available* at the seams that
    # already fire (SessionStart / SessionEnd->IDLE / long_run). Refreshed
    # each boundary; standing (never cleared) otherwise -- read only by a
    # pull surface (render.scene / action.do("scene")), never auto-pushed.
    if etype in _SCENES:
        new["scene"] = _SCENES[etype]

    new["last_event"] = etype

    prev_stage = new["stage"]
    apply_growth(new)                    # may advance stage; never regress
    new["evolved"] = new["stage"] != prev_stage   # transient reveal flag

    # v1.7 Identity: crystallize `adult_form` the moment a pet first becomes an
    # adult (bond >= 50) -- and lazily backfill it for any pre-v1.7 adult on
    # its next event (OPEN-1), since a pre-v1.7 file's adult_form loads as
    # None either way. FORWARD-ONLY like `stage`, not write-once like
    # `first_seen` (OPEN-4): once crystallized, the base persona may deepen
    # EXACTLY ONCE into the rare "bonded" variant if bond later reaches 80+;
    # it never regresses and never leaves "bonded" once there.
    if new["stage"] == "adult":
        if new.get("adult_form") is None:
            new["adult_form"] = composite.adult_variant(new)
        elif new["adult_form"] != "bonded" and composite.adult_variant(new) == "bonded":
            new["adult_form"] = "bonded"   # one-way deepening only

    # v1.5 S3: append a warm, fixed flavor line for genuine shared "moments"
    # only (and one for an evolution that just happened). Bounded to LOG_CAP,
    # flavor-only -- never a counter, never a timestamp, never a regret ledger,
    # and it never touches bond/points/milestones/sessions/stage.
    if etype in _LOG_LINE:
        new["log"] = _append_log(new.get("log"), _LOG_LINE[etype])
    if new["evolved"]:
        new["log"] = _append_log(new.get("log"), "grew a little")

    # v1.8 U-B: forward-only keepsake discovery, well past the pinned
    # early-return. `eligible_keepsakes` is itself monotonic (every gate
    # reads a monotonic/forward-only field), so this union can only ever
    # GROW the set -- never remove, never re-lock. One fixed, banned-vocab
    # -swept reveal line marks the moment (never per-keepsake, never a count).
    newly = composite.eligible_keepsakes(new) - set(new["keepsakes"])
    if newly:
        new["keepsakes"] = new["keepsakes"] + sorted(newly)
        new["log"] = _append_log(new.get("log"), _KEEPSAKE_LOG_LINE)

    validate(new)                        # the result is always a safe pet
    return new
