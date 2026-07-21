"""Durable, corruption-safe persistence for the pet.

A companion must never break the user's session, so:

* :func:`load` NEVER raises. A missing, unreadable, or corrupt state file
  simply yields a fresh default pet.
* :func:`save` is atomic: it writes to a temp file in the same directory and
  then :func:`os.replace` swaps it in, so a crash mid-write cannot corrupt an
  existing pet.

State scope decision (see docs/knowledge-base.md §8): **one persistent pet per
user**, shared across all projects, for cross-session attachment and continuity.
"""

from __future__ import annotations

import json
import os
import tempfile

from .model import InvalidState, default_state, validate

# One pet per user, under the user-scoped Claude Code directory. Overridable via
# the LARARIUM_STATE env var (useful for tests and for relocating the pet).
# Resolved at CALL time so the env var can be set after import.
def _default_path() -> str:
    return os.environ.get("LARARIUM_STATE") or os.path.expanduser(
        "~/.claude/lararium/state.json"
    )


# Import-time snapshot, kept for display / back-compat.
DEFAULT_PATH = _default_path()


def load(path: str = None) -> dict:
    """Load the pet, or a fresh default. Never raises -- a bad file is not fatal."""
    path = path or _default_path()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            state = json.load(handle)
        validate(state)
        # Backfill-on-load: an older state.json (pre-Phase-4) will not carry
        # `first_seen` at all. It is OPTIONAL in validate(), so the file loads
        # intact -- bond/stage/etc are never touched -- and we simply add the
        # missing key back as null so callers see a consistent shape. The
        # field is stamped for real on the next SESSION_START (transition.py).
        state.setdefault("first_seen", None)
        # Same backfill discipline for `equipped` (s3, cosmetic shop): an
        # older file simply has no shop yet -- it stays a valid, unmodified
        # pet, and `equipped` shows up as null until the user buys/equips.
        state.setdefault("equipped", None)
        # The v1.5 "soft tick" ambient fields follow the exact same discipline:
        # a pre-v1.5 file has none of them, loads intact (bond/stage untouched),
        # and they simply appear at their neutral defaults. `presence` starts at
        # its lifetime floor (0), `session_warmth` fresh (0), no observation yet.
        state.setdefault("last_observed_at", None)
        state.setdefault("session_warmth", 0)
        state.setdefault("presence", 0)
        state.setdefault("log", [])
        # v1.7 fields follow the exact same discipline: a pre-v1.7 file has
        # neither `adult_form` nor `scene` -- it loads intact (bond/stage/etc
        # untouched) and both simply appear at their neutral default of None.
        # A pre-v1.7 ADULT is lazily crystallized on its next `transition`
        # call (OPEN-1), never reset here.
        state.setdefault("adult_form", None)
        state.setdefault("scene", None)
        # v1.8 U-B: same discipline -- a pre-v1.8 file has no `keepsakes` at
        # all; it loads intact (bond/stage/etc untouched) and simply appears
        # at its neutral, empty default.
        state.setdefault("keepsakes", [])
        # v1.8 U-C: same discipline -- a pre-v1.8 file has no `ambient` at
        # all; it loads intact and simply appears at its neutral default of
        # None. Only `tick` ever sets it for real, on the next credited gap.
        state.setdefault("ambient", None)
        # v1.8 U-D: same discipline -- a pre-v1.8 file has no `goal` at all;
        # it loads intact and simply appears at its neutral default of
        # None. Only the explicit `/lar.goal` verb ever sets it.
        state.setdefault("goal", None)
        return state
    except (OSError, ValueError, InvalidState):
        # OSError: missing/unreadable. ValueError: bad JSON. InvalidState: unsafe.
        # In every case, hand back a healthy pet rather than breaking the session.
        return default_state()


def save(state: dict, path: str = None) -> None:
    """Atomically persist a *validated* pet to ``path``."""
    path = path or _default_path()
    validate(state)
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".state-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(state, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(tmp, path)            # atomic on POSIX and Windows
    except BaseException:
        # Leave no half-written temp file behind on any failure.
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
