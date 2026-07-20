"""Presentation layer: turn a pet state into friendly text.

Pure and side-effect free (tested in tests/test_render.py). The only callers
that do I/O are the thin CLI entrypoints (``lararium.statusline`` /
``lararium.pet``), invoked by the shell wrappers in ``bin/``.

Design constraints carried from docs/knowledge-base.md:
  * Calm and minimal -- no numbers that read like a score (P0 rule 4: no
    surveillance framing). We show a face and a feeling, never a metric to chase.
  * Never attention-seeking; phrasing is gentle, and a setback reads as
    *reassuring*, never disappointed or blaming.
"""

from __future__ import annotations

import datetime
import os
import unicodedata

from . import cosmetics

# Placeholder creature art by life stage (a real sprite set is a later phase).
_CREATURE = {
    "egg": "🥚",
    "baby": "🐣",
    "child": "🐤",
    "teen": "🐥",
    "adult": "🐦",
}

# The adult form is a pleasant surprise, lightly shaped by *how you tend to
# work* -- never a grade. Win-heavy runs soar; long-presence runs settle in;
# a long, deeply-shared history is its own quiet variant.
_ADULT_VARIANTS = {
    "highflyer": "🦅",   # many wins per session
    "nightowl": "🦉",    # shows up often, steady
    "bonded": "🕊",       # long, deeply shared history
    "steady": "🐦",      # a balanced companion
}


def _adult_variant_key(state) -> str:
    milestones = state.get("milestones", 0) or 0
    sessions = state.get("sessions", 0) or 0
    bond = state.get("bond", 0) or 0
    if bond >= 80 and milestones and sessions:
        return "bonded"
    if milestones >= (sessions + 1) * 2:
        return "highflyer"
    if sessions > milestones:
        return "nightowl"
    return "steady"


def creature_for(state) -> str:
    stage = state.get("stage")
    if stage == "adult":
        return _ADULT_VARIANTS.get(_adult_variant_key(state), _DEFAULT_CREATURE)
    return _CREATURE.get(stage, _DEFAULT_CREATURE)


def _quiet() -> bool:
    """Graceful retreat: LARARIUM_QUIET suppresses the (soft) invitation glyph."""
    return bool(os.environ.get("LARARIUM_QUIET"))


def _wish_suffix(state, quiet: bool) -> str:
    return " ☕?" if state.get("wish") and not quiet else ""


def _equipped_glyph(state) -> str:
    """The decorative glyph for ``state["equipped"]``, or ``""``.

    Purely cosmetic (AC-SH-6): an unknown/stale/absent ``equipped`` id
    degrades to no glyph, never an error -- same graceful-degradation
    discipline as the rest of this module.
    """
    return cosmetics.glyph_for(state.get("equipped"))


def _parse_hhmm(value):
    """Parse an ``"HH:MM"`` string to minutes-since-midnight, or ``None``."""
    try:
        hour_str, minute_str = str(value).split(":", 1)
        hour, minute = int(hour_str), int(minute_str)
        if 0 <= hour < 24 and 0 <= minute < 60:
            return hour * 60 + minute
    except (ValueError, AttributeError, TypeError):
        pass
    return None


def _in_quiet_hours(quiet_hours, now) -> bool:
    """Is the injected local ``now`` inside the ``{start, end}`` window?

    Display-only: takes an already-resolved ``now`` (never reads the clock
    itself -- that seam lives at the render/statusline entrypoint, AC-S2-6).
    Malformed or absent input is always "not quiet" (fails open to visible).
    """
    if not quiet_hours or now is None:
        return False
    start = _parse_hhmm(quiet_hours.get("start") if isinstance(quiet_hours, dict) else None)
    end = _parse_hhmm(quiet_hours.get("end") if isinstance(quiet_hours, dict) else None)
    if start is None or end is None:
        return False
    try:
        current = now.hour * 60 + now.minute
    except AttributeError:
        return False
    if start <= end:
        return start <= current < end
    return current >= start or current < end   # wraps past midnight


def _continuity_phrase(state) -> str:
    """A warm, qualitative shared-history phrase for a returning pet.

    Coarse words only -- NEVER a count (no session/bond tally; that lives only
    in ``statusline``'s explicit exclusion, tested separately). Only surfaces
    once the pet has actually returned for a second session and has an origin
    date to speak from; a brand-new pet gets nothing to say here yet.
    """
    if (state.get("sessions") or 0) < 2 or not state.get("first_seen"):
        return ""
    try:
        since = datetime.date.fromisoformat(str(state["first_seen"])).strftime("%B %Y")
        return f"together since {since} — we've shared a good stretch."
    except (ValueError, TypeError):
        return "we've shared a good stretch together."

# A gentle phrase for each mood. Setback -> reassuring, never blaming.
_PHRASE = {
    "calm": "keeping you company",
    "content": "content",
    "happy": "happy",
    "curious": "curious what we're building",
    "cozy": "cozy company while it runs",
    "sleepy": "resting nearby",
    "cheering": "cheering a win with you",
    "reassuring": "here with you — we'll get it",
}

# A small, distinct accent per mood -- purely decorative richness (never a
# score, never animated). Every mood in model.MOODS MUST map to a non-empty
# glyph here (AC-S2-1); a future mood added to model.py without a matching
# entry here is a genuine gap, not something to default silently forever.
_MOOD_ACCENT = {
    "calm": "·",
    "content": "◦",
    "happy": "✿",
    "curious": "?",
    "cozy": "~",
    "sleepy": "z",
    "cheering": "!",
    "reassuring": "◡",
}
_DEFAULT_ACCENT = "·"

_DEFAULT_CREATURE = "🥚"
_DEFAULT_PHRASE = "keeping you company"
_FALLBACK_LINE = "🥚 Lar · keeping you company"


def _phrase(mood) -> str:
    return _PHRASE.get(mood, _DEFAULT_PHRASE)


def _accent(mood) -> str:
    return _MOOD_ACCENT.get(mood, _DEFAULT_ACCENT)


# Which soft feeling a derived session warmth reads as, when the pet is at rest.
# Same buckets the mood scorer uses -- calm -> content -> cozy -> sleepy.
_WARMTH_MOOD = ((2, "calm"), (5, "content"), (8, "cozy"))


def _display_mood(mood, warmth):
    """The feeling to *show*, given an optional derived session ``warmth``.

    Purely a display choice (never written back): when the stored mood is the
    neutral resting ``calm``, a warmer session may be shown a touch cozier
    (calm -> content -> cozy -> sleepy) so a long, quiet session reads as lived-in
    rather than static. When ``warmth`` is ``None`` -- the render-layer default,
    and every non-statusline caller -- the stored mood is shown verbatim, so this
    is fully backward-compatible. A number is never shown; only the feeling.
    """
    if warmth is None or mood != "calm":
        return mood
    for ceiling, soft in _WARMTH_MOOD:
        if warmth <= ceiling:
            return soft
    return "sleepy"


def statusline(state, columns=None, now=None, muted=False, quiet_hours=None, warmth=None) -> str:
    """One compact, calm line: ``<creature><cosmetic> <name> <accent> <feeling>``.

    A brief ``✨`` marks a just-happened evolution; a soft ``☕?`` is a standing,
    ignorable invitation. If ``equipped`` names a known cosmetic (AC-SH-6), its
    glyph is glued right after the creature -- purely decorative, never a
    score or a price. Width-aware: only the phrase is trimmed on overflow --
    the creature, cosmetic, name, sparkle, and invitation always survive.
    Never raises.

    ``muted`` is the hard off-switch (AC-S2-2): when true the pet line is
    empty, full stop -- no fallback egg, nothing, and this takes precedence
    over any equipped cosmetic too. ``now``/``quiet_hours`` are the
    injectable clock seam (AC-S2-4/6): quiet hours only ever suppress the
    wish glyph, same as ``LARARIUM_QUIET`` (AC-S2-3) -- never the whole line,
    and neither reads a real clock here; that happens only at the entrypoint.
    """
    if muted:
        return ""
    try:
        quiet = _quiet() or _in_quiet_hours(quiet_hours, now)
        name = str(state.get("name") or "Lar")
        spark = " ✨" if state.get("evolved") else ""
        cosmetic = _equipped_glyph(state)
        head = f"{creature_for(state)}{cosmetic} {name}{spark}"
        mood = _display_mood(state.get("mood"), warmth)
        phrase = _phrase(mood)
        sep = f" {_accent(mood)} "
        wish = _wish_suffix(state, quiet)
        line = f"{head}{sep}{phrase}{wish}"
        if columns and columns > 0 and _cellwidth(line) > columns:
            budget = columns - _cellwidth(head) - _cellwidth(wish) - _cellwidth(sep) - 1
            trimmed = phrase[:budget].rstrip() if budget > 0 else ""
            line = f"{head}{sep}{trimmed}…{wish}" if trimmed else f"{head}{wish}"
        return line
    except Exception:
        return _FALLBACK_LINE


def checkin(state) -> str:
    """A warm, low-key check-in for the /pet command (two short lines)."""
    try:
        name = str(state.get("name") or "Lar")
        stage = state.get("stage", "egg")
        base = f"{creature_for(state)} {name} is {_phrase(state.get('mood'))}"
        line1 = base + (" — and just grew up! ✨" if state.get("evolved") else ".")
        treat = ""
        if state.get("wish") and not _quiet():
            treat = " A snack or a play would be a treat, whenever you feel like it."
        line2 = f"   {stage} stage — here whenever you need a breath.{treat}"
        lines = [line1, line2]
        continuity = _continuity_phrase(state)
        if continuity:
            lines.append(f"   {continuity}")
        # v1.5 S3: a warm "lately" line for the /lar.pet surface only -- the most
        # recent shared moment, never a count, never a ledger. The statusline
        # deliberately never shows this (it stays minimal).
        log = state.get("log") or []
        if log:
            lines.append(f"   lately — {log[-1]}.")
        return "\n".join(lines)
    except Exception:
        return f"{_FALLBACK_LINE}."


def _cellwidth(text: str) -> int:
    """Rough terminal display width; wide/emoji code points count as 2 cells.

    Not exact for ZWJ / grapheme clusters, but it errs toward trimming a little
    early, which is the safe direction for not overflowing the status row.
    """
    width = 0
    for ch in text:
        if unicodedata.combining(ch):
            continue
        width += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return width
