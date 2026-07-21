"""The pull-based "soft tick": a pure, additive-only advance of ambient state.

This is a SIBLING of :func:`lararium.transition.transition`, never threaded
into it. Where ``transition`` reacts to an *event*, ``tick`` reacts only to
*elapsed time* -- and it does so as a decay-free game loop (Nystrom's "fixed
update, variable render", adapted to a harness with no background process):

* PURE -- no ``time``, no ``random``, no I/O. It takes a *scalar* ``elapsed``
  (seconds), never a live clock; the wall clock is read only at the entrypoints
  (``hook.py`` / ``statusline.py``) and passed in as a number.
* ADDITIVE-ONLY and CAPPED -- ``session_warmth`` and ``presence`` only ever
  climb (or stay put), and never past their caps. There is no "cooling down":
  a field that decreased with elapsed would be decay, which this project bans.
* IDEMPOTENT at ``elapsed == 0`` -- zero units means the output is deep-equal
  to the input.
* HOSTILE-SAFE -- a negative, ``None``, ``NaN``, infinite, string, or huge
  ``elapsed`` clamps to ``0``; tick must NEVER subtract, never raise.
* The caller's state is never mutated; a new state is returned.
"""

from __future__ import annotations

import copy

from .model import PRESENCE_CAP, SESSION_WARMTH_CAP, validate

TICK_UNIT_SECONDS = 300      # 5 real minutes = 1 soft warmth/presence unit
MAX_ELAPSED_SECONDS = 3600   # per-tick clamp: an away-gap credits <= 1h, never a penalty

# v1.8 U-C: a fixed, small vocabulary of the pet's autonomous idle moments --
# never a number, never a count, never a decay. Set ONLY when a real elapsed
# gap credits >=1 unit (see `tick` below); a gap of 0 sets NOTHING, which is
# what keeps `tick(state, 0) == state` sacred.
AMBIENT_MOMENTS = (
    "sunbeam_nap",
    "tidied_corner",
    "watched_cursor",
    "windowsill_watch",
    "hummed_along",
    "stretched",
)


def _pick(presence: int, units: int) -> int:
    """A pure, deterministic index into AMBIENT_MOMENTS -- no clock, no
    randomness. Lifetime ``presence`` shapes which moment surfaces (a richer
    idle life as presence accumulates); ``units`` adds a little variety
    within a single credited gap.
    """
    return (presence + units) % len(AMBIENT_MOMENTS)


def _coerce_elapsed(elapsed) -> int:
    """Clamp ``elapsed`` to ``[0, MAX_ELAPSED_SECONDS]``.

    Negative / ``None`` / ``NaN`` / infinite / string / huge inputs all collapse
    to a bounded, non-negative integer. It NEVER returns a negative number --
    that is the structural guarantee that ``tick`` can only ever add.
    """
    try:
        seconds = int(elapsed)   # int(nan)/int(inf)/int('x')/int(None) all raise
    except (TypeError, ValueError, OverflowError):
        return 0
    if seconds < 0:
        return 0
    return min(seconds, MAX_ELAPSED_SECONDS)


def tick(state: dict, elapsed) -> dict:
    """Advance ambient state by ``elapsed`` seconds. Pure, additive-only, capped.

    ``session_warmth`` and ``presence`` each gain ``elapsed // TICK_UNIT_SECONDS``
    units (never negative, always capped). No other field is touched -- ticking
    is time passing, not an event, so it never grows bond/points/milestones/
    sessions/stage and never resets warmth (that is a session-start concern).
    """
    validate(state)                      # never operate on a corrupt pet
    new = copy.deepcopy(state)           # never mutate the caller's state

    units = _coerce_elapsed(elapsed) // TICK_UNIT_SECONDS
    warmth = new.get("session_warmth", 0) or 0
    presence = new.get("presence", 0) or 0
    new["session_warmth"] = min(SESSION_WARMTH_CAP, max(0, warmth) + units)
    new["presence"] = min(PRESENCE_CAP, max(0, presence) + units)

    # v1.8 U-C: ambient life advances ONLY when a real elapsed gap credits
    # >=1 unit -- gap-only-credits (red line 3). This is what keeps
    # `tick(state, 0) == state` sacred: at zero units, `ambient` is left
    # completely untouched (never even backfilled), and a hostile/huge/
    # negative elapsed (which `_coerce_elapsed` clamps to 0 units) sets no
    # ambient either. A marker refresh, never a count, never a decrement.
    if units > 0:
        new["ambient"] = AMBIENT_MOMENTS[_pick(new["presence"], units)]

    validate(new)                        # the result is always a safe pet
    return new
