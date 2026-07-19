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
    """Best-effort -> (hook_event, tool_name, command, ok, source).

    Per the verified schema, Bash results live under ``tool_output`` with an
    ``exit_code`` (0 = success). We also tolerate ``tool_response`` and a few
    error flags as fallbacks, so a minor schema drift degrades to "neutral"
    rather than a wrong reaction.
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
    return hook_event, tool_name, command, ok, source


def _event_for(payload: dict):
    from . import events as E
    from .classify import classify

    hook_event, tool_name, command, ok, source = _extract(payload)

    if hook_event == "SessionStart":
        # Greet on a genuine new/resumed session; stay quiet on compact/clear so
        # the pet doesn't "re-greet" mid-session.
        if source in (None, "startup", "resume"):
            return {"type": E.SESSION_START}
        return None
    if hook_event == "SessionEnd":
        return {"type": E.IDLE}  # settle to a calm goodbye
    if hook_event in ("PostToolUse", "PostToolUseFailure"):
        etype = classify(tool_name, command, ok)
        return {"type": etype} if etype else None
    return None


def main() -> int:
    try:
        event = _event_for(_read_stdin())
        if event is not None:
            from .storage import load, save
            from .transition import transition

            save(transition(load(), event))
    except Exception:
        pass  # never break the user's session over the pet
    return 0  # ALWAYS non-blocking


if __name__ == "__main__":
    raise SystemExit(main())
