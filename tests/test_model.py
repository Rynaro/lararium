"""Tests for the core data model: validation and the default state shape."""

import unittest

from lararium import default_state, validate
from lararium.model import (
    DEFAULT_MOOD,
    FORBIDDEN_KEYS,
    LOG_CAP,
    PRESENCE_CAP,
    SESSION_WARMTH_CAP,
    STAGES,
    InvalidState,
    _REQUIRED,
)


class ModelValidate(unittest.TestCase):
    def test_first_seen_is_optional(self):
        # A state dict holding every current _REQUIRED key -- and nothing
        # else -- but no `first_seen` key at all (the pre-Phase-4 shape).
        minimal = {
            "schema_version": 1,
            "name": "Lar",
            "stage": STAGES[0],
            "mood": DEFAULT_MOOD,
            "bond": 0,
            "points": 0,
            "cosmetics": [],
            "milestones": 0,
            "sessions": 0,
        }
        self.assertEqual(set(minimal.keys()), set(_REQUIRED))
        self.assertNotIn("first_seen", minimal)
        validate(minimal)  # must not raise InvalidState

    def test_default_state_first_seen_defaults_to_none(self):
        state = default_state()
        self.assertIn("first_seen", state)
        self.assertIsNone(state["first_seen"])
        validate(state)

    def test_equipped_is_optional(self):
        # A pre-s3 shape: every _REQUIRED key, plus first_seen, but no
        # `equipped` key at all -- must still validate cleanly.
        minimal = {
            "schema_version": 1,
            "name": "Lar",
            "stage": STAGES[0],
            "mood": DEFAULT_MOOD,
            "bond": 0,
            "points": 0,
            "cosmetics": [],
            "milestones": 0,
            "sessions": 0,
            "first_seen": None,
        }
        self.assertNotIn("equipped", minimal)
        validate(minimal)  # must not raise InvalidState

    def test_default_state_equipped_defaults_to_none(self):
        state = default_state()
        self.assertIn("equipped", state)
        self.assertIsNone(state["equipped"])
        validate(state)


class AmbientFields(unittest.TestCase):
    """v1.5 S1: the ambient fields are optional and range-validated."""

    def test_ambient_fields_are_optional(self):
        """AC-S1-5: a state with every _REQUIRED key but no ambient field validates."""
        minimal = {
            "schema_version": 1,
            "name": "Lar",
            "stage": STAGES[0],
            "mood": DEFAULT_MOOD,
            "bond": 0,
            "points": 0,
            "cosmetics": [],
            "milestones": 0,
            "sessions": 0,
        }
        self.assertEqual(set(minimal.keys()), set(_REQUIRED))
        for field in ("session_warmth", "presence", "last_observed_at", "log"):
            self.assertNotIn(field, minimal)
        validate(minimal)  # must not raise InvalidState

    def test_validate_rejects_out_of_range_ambient(self):
        """AC-S1-6: out-of-range / bool / non-int session_warmth or presence raises."""
        for bad in (SESSION_WARMTH_CAP + 1, -1, True, "x"):
            with self.assertRaises(InvalidState):
                validate(default_state() | {"session_warmth": bad})
        for bad in (PRESENCE_CAP + 1, -1, True, "x"):
            with self.assertRaises(InvalidState):
                validate(default_state() | {"presence": bad})

    def test_last_observed_at_must_be_none_or_nonneg_int(self):
        validate(default_state() | {"last_observed_at": None})
        validate(default_state() | {"last_observed_at": 0})
        validate(default_state() | {"last_observed_at": 1_700_000_000})
        for bad in (-1, True, "now", 1.5):
            with self.assertRaises(InvalidState):
                validate(default_state() | {"last_observed_at": bad})

    def test_validate_rejects_bad_log(self):
        """AC-S3-5: a log over LOG_CAP or with a non-string entry raises."""
        with self.assertRaises(InvalidState):
            validate(default_state() | {"log": ["x"] * (LOG_CAP + 1)})
        with self.assertRaises(InvalidState):
            validate(default_state() | {"log": [1, 2]})
        with self.assertRaises(InvalidState):
            validate(default_state() | {"log": "not a list"})
        # A full-but-legal log is fine.
        validate(default_state() | {"log": ["a", "b", "c", "d", "e"]})


class ForbiddenKeys(unittest.TestCase):
    def test_default_state_has_no_forbidden_keys(self):
        """AC-X-2: no FORBIDDEN_KEYS member appears after the v1.5 additions."""
        self.assertFalse(FORBIDDEN_KEYS & default_state().keys())


if __name__ == "__main__":
    unittest.main()
