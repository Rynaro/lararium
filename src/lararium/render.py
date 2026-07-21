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

from . import composite, cosmetics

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
# a long, deeply-shared history is its own quiet variant. v1.8 U-A adds
# "artisan" -- a long, matched history of wins and sessions, patient and
# careful -- with zero new mechanic (composite.adult_variant, unchanged seam).
_ADULT_VARIANTS = {
    "highflyer": "🦅",   # many wins per session
    "nightowl": "🦉",    # shows up often, steady
    "bonded": "🕊",       # long, deeply shared history
    "steady": "🐦",      # a balanced companion
    "artisan": "🦢",     # a long, matched history of wins and sessions
}


def creature_for(state) -> str:
    """The pet's glyph for its current stage -- for an adult, the crystallized
    ``adult_form`` (v1.7 Identity) if one is stamped, else the live
    ``composite.adult_variant`` derivation (a pre-v1.7 adult, or one this very
    event just grew into, before `transition` has had a chance to stamp it).
    An unknown/stale adult_form id degrades to `_DEFAULT_CREATURE`, same
    graceful-degradation discipline as `equipped` (AC-SH-6).
    """
    stage = state.get("stage")
    if stage == "adult":
        variant = state.get("adult_form") or composite.adult_variant(state)
        return _ADULT_VARIANTS.get(variant, _DEFAULT_CREATURE)
    return _CREATURE.get(stage, _DEFAULT_CREATURE)


def _quiet() -> bool:
    """Graceful retreat: LARARIUM_QUIET suppresses the (soft) invitation glyph."""
    return bool(os.environ.get("LARARIUM_QUIET"))


def _wish_suffix(state, quiet: bool) -> str:
    return " ☕?" if state.get("wish") and not quiet else ""


def _scene_suffix(state, quiet: bool) -> str:
    """A tiny, passive ``✦?`` marker that a transition-scene is standing --
    mirrors `_wish_suffix` exactly: mute/quiet-suppressed, ignorable forever,
    never the scene body itself (that only opens on the pull, `scene()`)."""
    return " ✦?" if state.get("scene") and not quiet else ""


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
    ignorable invitation, and a tiny ``✦?`` (v1.7 Ritual) marks a standing
    transition-scene, opened only via the ``scene()`` pull -- never here. If
    ``equipped`` names a known cosmetic (AC-SH-6), its glyph is glued right
    after the creature -- purely decorative, never a score or a price.
    Width-aware: only the phrase is trimmed on overflow -- the creature,
    cosmetic, name, sparkle, invitation, and scene marker always survive.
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
        scene_marker = _scene_suffix(state, quiet)
        line = f"{head}{sep}{phrase}{wish}{scene_marker}"
        if columns and columns > 0 and _cellwidth(line) > columns:
            budget = (
                columns - _cellwidth(head) - _cellwidth(wish)
                - _cellwidth(scene_marker) - _cellwidth(sep) - 1
            )
            trimmed = phrase[:budget].rstrip() if budget > 0 else ""
            line = (
                f"{head}{sep}{trimmed}…{wish}{scene_marker}"
                if trimmed else f"{head}{wish}{scene_marker}"
            )
        return line
    except Exception:
        return _FALLBACK_LINE


# --- v1.8 U-C: the ambient idle-life line ------------------------------------
#
# A fixed, present-tense phrase per tick.AMBIENT_MOMENTS id -- never "while
# you were away / you missed / you should", always "while it was quiet"
# (present-tense, never guilt-framed). Surfaced ONLY on the /lar.pet
# check-in (never the statusline -- the status row stays terse, OPEN-5) and
# ONLY when not muted/quiet (graceful retreat, same discipline as the wish
# treat line and the scene/wish glyphs).
_AMBIENT_LINE = {
    "sunbeam_nap": "naps in a stray patch of sunlight",
    "tidied_corner": "tidies its little corner of the desk",
    "watched_cursor": "watches the cursor blink for a while",
    "windowsill_watch": "keeps a quiet watch from the windowsill",
    "hummed_along": "hums quietly along with the fan",
    "stretched": "stretches, then curls back up contentedly",
}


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
        # v1.8 U-C: a warm "while it was quiet" line for a recent ambient
        # moment -- present-tense, mute-able, never on the statusline.
        ambient_phrase = _AMBIENT_LINE.get(state.get("ambient"))
        if ambient_phrase and not _quiet():
            lines.append(f"   while it was quiet — Lar {ambient_phrase}.")
        # v1.8 U-D: an optional, present-tense witness line for a held goal
        # -- mute-able, NEVER a completion-status word (a held goal simply
        # sits, warm and silent, until the user explicitly acts on it).
        goal = _goal_text(state)
        if goal and not _quiet():
            lines.append(f"   {_GOAL_CHECKIN_PREFIX} {goal}.")
        return "\n".join(lines)
    except Exception:
        return f"{_FALLBACK_LINE}."


# --- v1.7 S3: the Ritual scene vignette --------------------------------------
#
# A small, fixed, flavor-only vignette per standing transition-scene id
# (transition._SCENES), *flavored* by the pure composite-state substrate's
# `stance`/`affinity` -- identity-reflecting flavor, done purely, never via a
# scorer weight and never via a count (see composite.py). Present-tense only;
# no "welcome back / missed / behind" framing -- fixed phrases, banned-vocab
# swept in tests/test_invariants.py::SceneIsSafe.

_SCENE_TITLE = {
    "arrival": "🏛 a quiet arrival",
    "farewell": "🏛 a soft goodbye",
    "vigil": "🏛 keeping vigil",
}

_SCENE_STANCE_LINE = {
    "arrival": {
        "settling": "Lar blinks awake, still settling into the world.",
        "growing": "Lar stretches, curious what today will bring.",
        "steady": "Lar settles in right beside you, steady as ever.",
        "spirited": "Lar bounds in, full of spark for whatever's next.",
        "focused": "Lar arrives already turning something over, calm and focused.",
        "bonded": "Lar leans in close the moment you arrive.",
    },
    "farewell": {
        "settling": "Lar tucks in for a quiet rest, unhurried.",
        "growing": "Lar curls up, already looking forward to next time.",
        "steady": "Lar settles down calmly, content with the day.",
        "spirited": "Lar gives one last happy hop before resting.",
        "focused": "Lar wraps up thoughtfully, already turning over tomorrow's thread.",
        "bonded": "Lar stays close for one last quiet moment before rest.",
    },
    "vigil": {
        "settling": "Lar waits patiently nearby, small and calm.",
        "growing": "Lar keeps a curious eye on the wait with you.",
        "steady": "Lar sits steady company while it runs.",
        "spirited": "Lar paces about, cheerfully eager for the result.",
        "focused": "Lar watches closely, quiet and absorbed in the work.",
        "bonded": "Lar stays right by your side through the wait.",
    },
}

_SCENE_AFFINITY_LINE = {
    "acquainted": "You two are just getting to know each other.",
    "companionable": "A companionable quiet settles between you.",
    "close": "A close, easy quiet settles between you.",
    "inseparable": "The kind of quiet that only comes from a long time together.",
}

_SCENE_NO_SCENE = "🏛 no scene standing right now — just a calm, ordinary moment together."


def scene(state) -> str:
    """A 2-6 line flavor vignette for the standing transition-scene.

    Keyed to ``state["scene"]`` and flavored by
    ``composite.derive(state)["stance"]``/``["affinity"]`` -- fixed phrases
    only, never a count, never a timestamp. A no-scene state, or an unknown
    scene id, degrades to a warm one-liner rather than an error. Pure and
    read-only: never mutates or saves anything (see ``action.do("scene")``).
    """
    try:
        state = state if isinstance(state, dict) else {}
        scene_id = state.get("scene")
        stance_lines = _SCENE_STANCE_LINE.get(scene_id)
        if not stance_lines:
            return _SCENE_NO_SCENE
        derived = composite.derive(state)
        stance_line = stance_lines.get(derived["stance"], stance_lines["steady"])
        affinity_line = _SCENE_AFFINITY_LINE.get(
            derived["affinity"], _SCENE_AFFINITY_LINE["acquainted"]
        )
        title = _SCENE_TITLE.get(scene_id, "🏛 a small scene")
        return "\n".join([title, f"   {stance_line}", f"   {affinity_line}"])
    except Exception:
        return _SCENE_NO_SCENE


# --- v1.8 U-B: the keepsakes listing -----------------------------------------
#
# Mirrors action.shop_listing's discipline EXACTLY: found-only, never a
# count, never an undiscovered blurb, never "locked"/"N of M". Absence is
# silence; a keepsake found is simply, warmly, there.

_KEEPSAKES_HEADER = "🗝  little keepsakes Lar has found along the way:"
_KEEPSAKES_EMPTY = "🗝  nothing found just yet — these come around as you and Lar share more time."


def keepsakes(state) -> str:
    """A warm, read-only listing of ONLY the discovered keepsake ids.

    No count, no "N of M", no undiscovered id or blurb -- an unknown id in
    ``state["keepsakes"]`` (a stale/future catalog entry) simply degrades to
    silence, same discipline as the rest of this module. Pure and read-only:
    never mutates or saves anything (see ``action.do("keepsakes")``).
    """
    try:
        state = state if isinstance(state, dict) else {}
        found = state.get("keepsakes") or []
        lines = [
            f"   {composite.KEEPSAKES[kid]['glyph']} {composite.KEEPSAKES[kid]['blurb']}"
            for kid in found
            if kid in composite.KEEPSAKES
        ]
        if not lines:
            return _KEEPSAKES_EMPTY
        return "\n".join([_KEEPSAKES_HEADER, *lines])
    except Exception:
        return _KEEPSAKES_EMPTY


# --- v1.8 U-D: the goal witness -----------------------------------------------
#
# A player-authored intention the pet HOLDS and CELEBRATES but never scores,
# tracks, or nags. Non-completion is ALWAYS invisible: there is no phrase
# anywhere below that shows a goal as pending, overdue, incomplete, behind,
# or on a deadline. GOAL_STATUS_BANNED is the hard sweep gate for that
# guarantee (tests/test_invariants.py::GoalIsAWitnessNeverAScore).

GOAL_STATUS_BANNED = frozenset(
    {"pending", "overdue", "incomplete", "unfinished", "deadline", "progress", "percent"}
)

_GOAL_NONE_LINE = "🕊  no intention set right now — /lar.goal <text> any time you like."
_GOAL_HELD_PREFIX = "🕊  holding this with you —"
_GOAL_SET_ACK_PREFIX = "🕊  got it — holding this with you:"
_GOAL_CLEAR_LINE = "🕊  set aside — no strings attached, whenever a new one comes to mind."
_GOAL_CELEBRATE_PREFIX = "🎉 a little celebration —"
_GOAL_CELEBRATE_SUFFIX = "held well, marked warmly."
_GOAL_CELEBRATE_NONE = (
    "🎉 a little celebration anyway — no intention was being held, and that's completely fine."
)
_GOAL_CHECKIN_PREFIX = "keeping your intention in mind:"

# Exposed as a flat tuple for the exhaustive banned-vocab sweep (mirrors
# SceneIsSafe::test_scene_vocabulary_dicts_are_flavor_only) -- the FIXED
# scaffolding only, never the user's own free-text goal.
_GOAL_PHRASES = (
    _GOAL_NONE_LINE,
    _GOAL_HELD_PREFIX,
    _GOAL_SET_ACK_PREFIX,
    _GOAL_CLEAR_LINE,
    _GOAL_CELEBRATE_PREFIX,
    _GOAL_CELEBRATE_SUFFIX,
    _GOAL_CELEBRATE_NONE,
    _GOAL_CHECKIN_PREFIX,
)


def _goal_text(state):
    goal = state.get("goal") if isinstance(state, dict) else None
    return goal if isinstance(goal, str) and goal else None


def goal_witness(state) -> str:
    """A present-tense read of the held goal, or the neutral not-holding
    line -- NEVER a completion-status word (GOAL_STATUS_BANNED). Pure and
    read-only: never mutates or saves anything (see ``action.do("goal")``).
    """
    try:
        goal = _goal_text(state)
        if not goal:
            return _GOAL_NONE_LINE
        return f"{_GOAL_HELD_PREFIX} {goal}"
    except Exception:
        return _GOAL_NONE_LINE


def goal_set_ack(state) -> str:
    """Acknowledge a freshly set/replaced goal -- warm, present-tense."""
    try:
        goal = _goal_text(state)
        if not goal:
            return _GOAL_NONE_LINE
        return f"{_GOAL_SET_ACK_PREFIX} {goal}"
    except Exception:
        return _GOAL_NONE_LINE


def goal_cleared(before) -> str:
    """A neutral "set aside" line -- never framed as loss/failure, the same
    mute-message discipline as ``action._MUTE_MSG``."""
    return _GOAL_CLEAR_LINE


def goal_celebration(before) -> str:
    """A warm, strictly growth-neutral celebration vignette for a completed
    goal (OPEN-4): the caller never changes bond/points/milestones/sessions
    for this -- not completing a goal costs exactly nothing."""
    try:
        goal = _goal_text(before)
        if not goal:
            return _GOAL_CELEBRATE_NONE
        return f'{_GOAL_CELEBRATE_PREFIX} "{goal}" — {_GOAL_CELEBRATE_SUFFIX}'
    except Exception:
        return _GOAL_CELEBRATE_NONE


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
