"""The event vocabulary the engine reacts to.

Every event below is either neutral or positive. None of them can harm the pet:
even a SETBACK (your test failed, your build broke) deepens the bond a little --
going through a hard moment together -- and only ever produces comfort, never
blame. Unknown / malformed events are handled as a safe no-op by the engine.
"""

from __future__ import annotations

# --- Ambient / lifecycle ---------------------------------------------------
SESSION_START = "session_start"  # a new session begins -> curious greeting
IDLE = "idle"                    # settle toward calm. NEVER a decay tick.
LONG_RUN = "long_run"            # a wait is in progress -> cozy company

# --- Coding signal ---------------------------------------------------------
WIN = "win"                      # tests / build / task succeeded -> cheering
SETBACK = "setback"             # an error/failure -> reassurance, never punishment

# --- Optional user joys (all penalty-free) --------------------------------
PET = "pet"                      # a check-in
FEED = "feed"                    # a cosmetic snack
PLAY = "play"                    # a quick play
SPEND = "spend"                 # explicit cosmetic purchase (points only)
EQUIP = "equip"                  # show an already-owned cosmetic (decorative only)

ALL = (
    SESSION_START, IDLE, LONG_RUN, WIN, SETBACK, PET, FEED, PLAY, SPEND, EQUIP,
)


def make_event(event_type: str, **payload) -> dict:
    """Build an event dict, e.g. ``make_event(SPEND, item="hat", amount=5)``."""
    return {"type": event_type, **payload}
