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

from . import events as E
from .growth import apply_growth
from .model import DEFAULT_MOOD, validate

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


def _clock() -> str:
    """The ONLY wall-clock seam in the pure core, and only for a one-time,
    write-once stamp (``first_seen``) -- never a decay tick. It is an explicit,
    named, monkeypatchable function (not a bare ``datetime.now()`` buried in
    the transition body) so a test can hold the date fixed if it needs to;
    callers may also bypass the clock entirely via ``event["today"]``.
    """
    return datetime.date.today().isoformat()


# Mood each event settles the pet into. Every value is in model.MOODS; none is
# harmful. Unknown events fall through to DEFAULT_MOOD ("calm").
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
            new["mood"] = _MOOD.get(etype, DEFAULT_MOOD)  # no-op -> neutral, never a penalty
    elif etype == E.EQUIP:
        # Purely decorative: only ever points `equipped` at an item already
        # owned; never grants ownership and never touches points, bond,
        # milestones, sessions, or stage (proven in test_invariants.py ::
        # test_cosmetics_never_affect_growth, AC-SH-7).
        item = event.get("item")
        if item and item in new["cosmetics"]:
            new["equipped"] = item
        new["mood"] = _MOOD.get(etype, DEFAULT_MOOD)
    else:
        new["mood"] = _MOOD.get(etype, DEFAULT_MOOD)   # unknown -> calm (safe)

    # A gentle, never-decaying invitation. Set once per session; fulfilled (and
    # only ever fulfilled -- never punished) by an optional feed/play. If it is
    # ignored forever, nothing bad happens: the pet stays exactly as well.
    new.setdefault("wish", None)
    if etype == E.SESSION_START:
        new["wish"] = "treat"
    elif etype in (E.FEED, E.PLAY):
        new["wish"] = None

    new["last_event"] = etype

    prev_stage = new["stage"]
    apply_growth(new)                    # may advance stage; never regress
    new["evolved"] = new["stage"] != prev_stage   # transient reveal flag

    validate(new)                        # the result is always a safe pet
    return new
