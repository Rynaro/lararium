"""Durable, corruption-safe persistence for per-user Lararium PREFERENCES.

Preferences (hard mute + quiet hours) are deliberately **not** pet state:
``storage.py`` owns the pet's ``state.json``; this module owns a sibling
``config.json`` so the two never mix (see ``docs/config.md``). Mirrors
``storage.py``'s atomic-write / never-raise discipline exactly, so a missing or
corrupt config degrades to safe, fully-visible defaults rather than breaking
the statusline.

Shape (all keys optional on disk; always normalized on load)::

    {"muted": false, "quiet_hours": null}
    {"muted": false, "quiet_hours": {"start": "22:00", "end": "07:00"}}

``quiet_hours`` is a display-suppression window keyed by ``"HH:MM"`` strings
(local time, may wrap past midnight, e.g. ``start > end``). It is read only at
the render entrypoint and passed in explicitly -- this module does no clock
reads and ``render.py`` does no file I/O, keeping the pure core clock-free
(AC-S2-6).
"""

from __future__ import annotations

import json
import os
import tempfile

# One preferences file per user, alongside the pet's state.json. Overridable
# via LARARIUM_CONFIG (useful for tests and for relocating prefs). Resolved at
# CALL time so the env var can be set after import (mirrors storage.py).
def _default_path() -> str:
    return os.environ.get("LARARIUM_CONFIG") or os.path.expanduser(
        "~/.claude/lararium/config.json"
    )


# Import-time snapshot, kept for display / back-compat.
DEFAULT_PATH = _default_path()


def default_config() -> dict:
    """The safe, fully-visible default: not muted, no quiet hours."""
    return {"muted": False, "quiet_hours": None}


def _valid_quiet_hours(value) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("start"), str)
        and isinstance(value.get("end"), str)
    )


def _normalize(data) -> dict:
    """Coerce a raw (possibly malformed) dict into a safe, well-shaped config."""
    if not isinstance(data, dict):
        return default_config()
    muted = data.get("muted", False)
    muted = muted if isinstance(muted, bool) else False
    quiet_hours = data.get("quiet_hours")
    quiet_hours = quiet_hours if _valid_quiet_hours(quiet_hours) else None
    return {"muted": muted, "quiet_hours": quiet_hours}


def load(path: str = None) -> dict:
    """Load preferences, or safe defaults. NEVER raises -- a bad file is not
    fatal; it just means the pet stays visible and unmuted (AC-S2-5)."""
    path = path or _default_path()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return _normalize(data)
    except (OSError, ValueError):
        # OSError: missing/unreadable. ValueError: bad JSON.
        return default_config()


def save(config: dict, path: str = None) -> None:
    """Atomically persist preferences to ``path`` (temp file + ``os.replace``,
    same discipline as ``storage.save``). Malformed input is normalized rather
    than rejected -- preferences are advisory, never a safety-critical record."""
    path = path or _default_path()
    safe = _normalize(config if isinstance(config, dict) else {})
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".config-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(safe, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(tmp, path)            # atomic on POSIX and Windows
    except BaseException:
        # Leave no half-written temp file behind on any failure.
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def set_muted(muted: bool, path: str = None) -> dict:
    """Load, flip ``muted``, persist, and return the resulting config. The
    durable write the ``/mute`` and ``/unmute`` commands rely on (AC-S2-7)."""
    path = path or _default_path()
    config = load(path)
    config["muted"] = bool(muted)
    save(config, path)
    return config
