"""Tests for the core data model: validation and the default state shape."""

import unittest

from lararium import default_state, validate
from lararium.model import STAGES, DEFAULT_MOOD, _REQUIRED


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


if __name__ == "__main__":
    unittest.main()
