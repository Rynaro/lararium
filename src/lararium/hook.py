"""Hook entrypoint: read a hook event on stdin, update the pet, and exit 0.

Wired ONLY to non-blockable hook events (PostToolUse, PostToolUseFailure,
SessionStart, SessionEnd) and it ALWAYS exits 0 with no decision output, so it
can never block or delay the user (P0 rule 3). Every error is swallowed — a
companion must not break the session.

Extraction is deliberately schema-tolerant: it reads the fields it needs from a
few likely spellings and infers success/failure from more than one signal, so a
minor schema difference degrades to "neutral" rather than a wrong reaction.
"""

from __future__ import annotations

import json
import sys
import time

# A tool call at or above this wall-clock duration (ms) counts as a "long run"
# worth cozy company, even when the tool itself is neutral (S4). 2 real minutes.
LONG_RUN_MS = 120000


def _read_stdin() -> dict:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        return payload if isinstance(payload, dict) else {}
    except Exception:
        return {}


def _first(payload: dict, *keys):
    for key in keys:
        if key in payload and payload[key] is not None:
            return payload[key]
    return None


def _extract(payload: dict):
    """Best-effort -> (hook_event, tool_name, command, ok, source, context_pct, duration_ms).

    Per the verified schema, Bash results live under ``tool_output`` with an
    ``exit_code`` (0 = success). We also tolerate ``tool_response`` and a few
    error flags as fallbacks, so a minor schema drift degrades to "neutral"
    rather than a wrong reaction. Two v1.5 signals (S4) ride along, read from
    fields already on the wire: the context-window fullness and the tool's
    wall-clock duration. Both are optional -- absent degrades to ``None``.
    """
    hook_event = _first(payload, "hook_event_name", "hookEventName", "hook_event")
    tool_name = _first(payload, "tool_name", "toolName")
    source = _first(payload, "source")

    tool_input = _first(payload, "tool_input", "toolInput") or {}
    command = tool_input.get("command") if isinstance(tool_input, dict) else None

    ok = True
    if hook_event == "PostToolUseFailure":
        ok = False
    else:
        out = _first(payload, "tool_output", "toolOutput", "tool_response") or {}
        if isinstance(out, dict):
            code = out.get("exit_code", out.get("exitCode"))
            if isinstance(code, int) and code != 0:
                ok = False
            if out.get("interrupted") or out.get("is_error") or out.get("error"):
                ok = False

    context_window = _first(payload, "context_window", "contextWindow") or {}
    context_pct = None
    if isinstance(context_window, dict):
        context_pct = context_window.get("used_percentage", context_window.get("usedPercentage"))

    cost = _first(payload, "cost") or {}
    duration_ms = None
    if isinstance(cost, dict):
        duration_ms = cost.get("total_duration_ms", cost.get("totalDurationMs"))

    return hook_event, tool_name, command, ok, source, context_pct, duration_ms


def _is_long_run(duration_ms) -> bool:
    """True if a tool ran at/above LONG_RUN_MS. Hostile durations -> False (safe)."""
    try:
        return int(duration_ms) >= LONG_RUN_MS
    except (TypeError, ValueError, OverflowError):
        return False


def _with_context(event: dict, context_pct):
    """Attach ``context_pct`` only when a real value exists.

    A brand-new key would break the exact-equality event contracts the older
    hooks rely on; the scorer reads ``event.get("context_pct")`` and treats a
    missing key exactly like ``None`` ("no signal"), so an absent value needs no
    key at all.
    """
    if context_pct is not None:
        event["context_pct"] = context_pct
    return event


def _event_for(payload: dict):
    from . import events as E
    from .classify import classify

    hook_event, tool_name, command, ok, source, context_pct, duration_ms = _extract(payload)

    if hook_event == "SessionStart":
        # Greet on a genuine new/resumed session; stay quiet on compact/clear so
        # the pet doesn't "re-greet" mid-session.
        if source in (None, "startup", "resume"):
            return _with_context({"type": E.SESSION_START}, context_pct)
        return None
    if hook_event == "SessionEnd":
        return _with_context({"type": E.IDLE}, context_pct)  # settle to a calm goodbye
    if hook_event in ("PostToolUse", "PostToolUseFailure"):
        etype = classify(tool_name, command, ok)
        if etype:
            return _with_context({"type": etype}, context_pct)
        # A neutral tool that nonetheless ran a long time is cozy company, not a
        # non-event: revive the otherwise-dead `long_run`. A check command still
        # classified to win/setback above, so this never overrides a real result.
        if _is_long_run(duration_ms):
            return _with_context({"type": E.LONG_RUN}, context_pct)
        return None
    return None


def main() -> int:
    try:
        event = _event_for(_read_stdin())
        if event is not None:
            from .storage import load, save
            from .tick import tick
            from .transition import transition

            now = int(time.time())               # entrypoint wall clock (I/O boundary)
            state = load()
            last = state.get("last_observed_at")
            elapsed = (now - last) if isinstance(last, int) and not isinstance(last, bool) else 0
            state = tick(state, elapsed)          # advance ambient time (pure)
            state = transition(state, event)      # react to the event (pure)
            state["last_observed_at"] = now       # stamp for the next elapsed
            save(state)
    except Exception:
        pass  # never break the user's session over the pet
    return 0  # ALWAYS non-blocking


if __name__ == "__main__":
    raise SystemExit(main())
