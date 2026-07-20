"""Tests for the pure presentation layer."""

import datetime
import os
import unittest

from lararium import cosmetics, default_state
from lararium.model import MOODS
from lararium.render import _CREATURE, _MOOD_ACCENT, checkin, creature_for, statusline


class Render(unittest.TestCase):
    def test_default_is_a_calm_egg(self):
        line = statusline(default_state())
        self.assertIn("🥚", line)
        self.assertIn("Lar", line)
        self.assertIn("keeping you company", line)

    def test_reflects_stage_and_mood(self):
        s = default_state() | {"stage": "baby", "mood": "cheering"}
        line = statusline(s)
        self.assertIn(_CREATURE["baby"], line)
        self.assertIn("cheering a win", line)

    def test_setback_reads_as_reassuring_not_blaming(self):
        line = statusline(default_state() | {"mood": "reassuring"})
        self.assertIn("we'll get it", line)
        for word in ("fail", "dead", "sick", "sad", "neglect", "error"):
            self.assertNotIn(word, line.lower())

    def test_no_score_numbers_leak_into_the_line(self):
        # Calm, not gamified: bond/points counts must never surface.
        s = default_state() | {"bond": 42, "points": 99, "mood": "happy"}
        line = statusline(s)
        self.assertNotIn("42", line)
        self.assertNotIn("99", line)

    def test_width_truncation_keeps_face_and_name(self):
        line = statusline(default_state() | {"mood": "curious"}, columns=12)
        self.assertIn("🥚", line)
        self.assertIn("Lar", line)

    def test_never_raises_on_garbage(self):
        for bad in ({}, {"stage": None, "mood": None}, {"name": 123}, None, 7):
            self.assertTrue(statusline(bad))   # falls back, never raises

    def test_checkin_is_warm_and_two_lines(self):
        text = checkin(default_state())
        self.assertIn("Lar", text)
        self.assertIn("breath", text)
        self.assertEqual(len(text.splitlines()), 2)

    def test_adult_form_varies_with_style(self):
        highflyer = default_state() | {"stage": "adult", "milestones": 10, "sessions": 1}
        nightowl = default_state() | {"stage": "adult", "milestones": 1, "sessions": 10}
        self.assertEqual(creature_for(highflyer), "🦅")
        self.assertEqual(creature_for(nightowl), "🦉")

    def test_wish_glyph_shows_only_when_wished(self):
        self.assertIn("☕?", statusline(default_state() | {"wish": "treat"}))
        self.assertNotIn("☕?", statusline(default_state()))

    def test_quiet_env_suppresses_the_invitation(self):
        s = default_state() | {"wish": "treat"}
        os.environ["LARARIUM_QUIET"] = "1"
        try:
            self.assertNotIn("☕?", statusline(s))
            self.assertNotIn("treat", checkin(s))
        finally:
            del os.environ["LARARIUM_QUIET"]

    def test_evolution_shows_a_sparkle(self):
        self.assertIn("✨", statusline(default_state() | {"stage": "baby", "evolved": True}))
        self.assertIn("grew up", checkin(default_state() | {"evolved": True}))

    def test_checkin_surfaces_continuity(self):
        s = default_state() | {"sessions": 2, "first_seen": "2026-01-15"}
        text = checkin(s)
        self.assertIn("together since", text.lower())
        self.assertEqual(len(text.splitlines()), 3)

    def test_checkin_omits_continuity_before_a_second_session_or_first_seen(self):
        one_session = default_state() | {"sessions": 1, "first_seen": "2026-01-15"}
        no_first_seen = default_state() | {"sessions": 5, "first_seen": None}
        for s in (one_session, no_first_seen, default_state()):
            self.assertNotIn("together since", checkin(s).lower())

    def test_statusline_shows_no_continuity_number(self):
        s = default_state() | {"sessions": 42, "bond": 99, "first_seen": "2026-01-15"}
        line = statusline(s)
        self.assertNotIn("42", line)
        self.assertNotIn("99", line)
        self.assertFalse(any(ch.isdigit() for ch in line))

    def test_adult_variant_bonded_for_long_deep_history(self):
        bonded = default_state() | {
            "stage": "adult", "bond": 90, "milestones": 3, "sessions": 3,
        }
        self.assertEqual(creature_for(bonded), "🕊")

    # --- AC-S2-1: every mood gets a non-empty accent -------------------------
    def test_every_mood_has_accent(self):
        for mood in MOODS:
            accent = _MOOD_ACCENT.get(mood)
            self.assertTrue(accent, f"mood {mood!r} has no accent")
            self.assertIsInstance(accent, str)

    # --- AC-S2-2: hard mute empties the pet line (pure-render proof; the
    # end-to-end entrypoint proof is tests/statusline.bats::hard_mute_hides_pet_line)
    def test_hard_mute_empties_the_line(self):
        s = default_state() | {"wish": "treat", "mood": "happy"}
        self.assertEqual(statusline(s, muted=True), "")
        # Muting is a superset of LARARIUM_QUIET/quiet-hours -- still empty.
        self.assertEqual(
            statusline(s, muted=True, quiet_hours={"start": "00:00", "end": "23:59"},
                       now=datetime.datetime(2026, 7, 19, 12, 0)),
            "",
        )

    # --- AC-S2-3: LARARIUM_QUIET + config.muted=False -> wish glyph omitted only
    def test_quiet_env_hides_wish_only(self):
        s = default_state() | {"wish": "treat"}
        os.environ["LARARIUM_QUIET"] = "1"
        try:
            # config.muted is false (statusline()'s own default) -- the call
            # matches AC-S2-3 verbatim: render.statusline(state).
            line = statusline(s)
            self.assertNotIn("☕?", line)
            self.assertIn("Lar", line)   # the line still renders -- not empty
        finally:
            del os.environ["LARARIUM_QUIET"]

    # --- AC-S2-4: injected quiet hours + config.muted=False -> wish glyph omitted only
    def test_quiet_hours_suppresses_wish(self):
        s = default_state() | {"wish": "treat"}
        now = datetime.datetime(2026, 7, 19, 23, 30)   # 23:30 local
        quiet_hours = {"start": "22:00", "end": "07:00"}   # wraps past midnight
        line = statusline(s, now=now, muted=False, quiet_hours=quiet_hours)
        self.assertNotIn("☕?", line)
        self.assertIn("Lar", line)

        # Outside the window, the wish glyph is back.
        awake = datetime.datetime(2026, 7, 19, 12, 0)
        line_awake = statusline(s, now=awake, muted=False, quiet_hours=quiet_hours)
        self.assertIn("☕?", line_awake)

    # --- AC-S2-5: missing/malformed config -> normal, unmuted render, no raise
    def test_config_missing_defaults_visible(self):
        from lararium.config import load as load_config

        missing_path = "/nonexistent/lararium-test-path/config.json"
        cfg = load_config(missing_path)
        self.assertFalse(cfg["muted"])
        self.assertIsNone(cfg["quiet_hours"])

        line = statusline(default_state(), muted=cfg["muted"], quiet_hours=cfg["quiet_hours"])
        self.assertIn("Lar", line)
        self.assertNotEqual(line, "")

    # --- AC-S2-6: the quiet-hours clock read never touches a counter
    def test_clock_read_is_display_only(self):
        s = default_state() | {"bond": 5, "milestones": 2, "sessions": 3, "points": 4}
        before = dict(s)
        now = datetime.datetime(2026, 7, 19, 23, 30)
        statusline(s, now=now, quiet_hours={"start": "22:00", "end": "06:00"})
        for counter in ("bond", "milestones", "sessions", "points"):
            self.assertEqual(s[counter], before[counter])

    # --- AC-SH-6: an equipped, known cosmetic renders its decorative glyph
    def test_equipped_cosmetic_renders(self):
        item_id, item = next(iter(cosmetics.CATALOG.items()))
        s = default_state() | {"equipped": item_id}
        line = statusline(s)
        self.assertIn(item["glyph"], line)
        self.assertIn("Lar", line)

    def test_unknown_equipped_id_degrades_gracefully(self):
        s = default_state() | {"equipped": "not_a_real_cosmetic"}
        line = statusline(s)
        self.assertIn("Lar", line)  # never raises, never breaks the line

    def test_no_equipped_cosmetic_adds_no_glyph(self):
        plain = statusline(default_state())
        equipped_id, item = next(iter(cosmetics.CATALOG.items()))
        decorated = statusline(default_state() | {"equipped": equipped_id})
        self.assertNotIn(item["glyph"], plain)
        self.assertIn(item["glyph"], decorated)

    # --- explicit interaction test: mute still wins even with a cosmetic
    # equipped (s2's hard off-switch takes precedence over any s3 decoration).
    def test_equipped_cosmetic_does_not_override_mute(self):
        item_id, _ = next(iter(cosmetics.CATALOG.items()))
        s = default_state() | {"equipped": item_id, "wish": "treat", "mood": "happy"}
        self.assertEqual(statusline(s, muted=True), "")

    # --- AC-S3-6: /lar.pet surfaces the most recent flavor line -------------
    def test_checkin_surfaces_log(self):
        s = default_state() | {"log": ["shared a little snack", "cheered a win with you"]}
        text = checkin(s)
        self.assertIn("lately", text.lower())
        self.assertIn("cheered a win with you", text)   # the MOST recent line
        self.assertNotIn("shared a little snack", text) # not older ones

    def test_checkin_without_log_stays_short(self):
        # An empty log adds no "lately" line -- a fresh pet's check-in is unchanged.
        text = checkin(default_state())
        self.assertNotIn("lately", text.lower())
        self.assertEqual(len(text.splitlines()), 2)

    # --- AC-S3-7: the statusline never shows a log entry --------------------
    def test_statusline_omits_log(self):
        marker = "cheered a win with you"
        s = default_state() | {"log": [marker], "mood": "cheering"}
        line = statusline(s)
        self.assertNotIn(marker, line)
        self.assertNotIn("lately", line.lower())

    # --- S1: the optional read-only warmth kwarg is backward-compatible -----
    def test_statusline_warmth_kwarg_is_display_only_and_optional(self):
        calm = default_state()  # stored mood "calm"
        # Default (no warmth) is byte-identical to today's render.
        self.assertEqual(statusline(calm), statusline(calm, warmth=None))
        # A warm session reads cozier for a resting pet -- but never a number.
        warm_line = statusline(calm, warmth=10)
        self.assertIn("Lar", warm_line)
        self.assertFalse(any(ch.isdigit() for ch in warm_line))


if __name__ == "__main__":
    unittest.main()
