"""CLI entrypoint for the statusline. Reads state, prints one calm line.

Invoked by ``bin/statusline.sh`` on every statusline refresh. It must NEVER
crash the status row, so every failure degrades to a safe fallback line. It
reads nothing from stdin (state comes from the state file); Claude Code's stdin
JSON is consumed by the wrapper, not needed here.

This is also the ONLY place that reads the real wall clock and the user's
mute/quiet-hours preferences -- both are I/O, so both stay out of the pure
``render`` core (AC-S2-6) and are simply passed in as explicit arguments.
"""

from __future__ import annotations

import datetime
import os
import sys


def main() -> int:
    try:
        from .config import load as load_config
        from .model import SESSION_WARMTH_CAP
        from .render import statusline
        from .storage import load
        from .tick import TICK_UNIT_SECONDS, _coerce_elapsed

        try:
            columns = int(os.environ.get("COLUMNS", "0")) or None
        except ValueError:
            columns = None

        state = load()  # never raises; a missing/corrupt file yields a fresh pet
        # never raises; a missing/corrupt config yields safe, visible defaults
        config = load_config()

        # READ-ONLY soft-tick derivation: the statusline may *display* how warm
        # the current session has grown, but it NEVER ticks and NEVER saves --
        # the write path lives solely in hook.py. This just derives a display
        # value on the fly from the last observation; the state file is untouched.
        now_dt = datetime.datetime.now()
        last = state.get("last_observed_at")
        if isinstance(last, int) and not isinstance(last, bool):
            derived_units = _coerce_elapsed(int(now_dt.timestamp()) - last) // TICK_UNIT_SECONDS
        else:
            derived_units = 0
        display_warmth = min(SESSION_WARMTH_CAP, (state.get("session_warmth") or 0) + derived_units)

        line = statusline(
            state,
            columns,
            now=now_dt,
            muted=config.get("muted", False),
            quiet_hours=config.get("quiet_hours"),
            warmth=display_warmth,
        )
        sys.stdout.write(line + "\n")
    except Exception:
        # Last-ditch: a calm egg beats a broken status row.
        sys.stdout.write("🥚 Lar · keeping you company\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
