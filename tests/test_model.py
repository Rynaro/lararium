"""Tests for the core data model: validation and the default state shape."""

import unittest

from lararium import default_state, validate
from lararium.model import (
    DEFAULT_MOOD,
    FORBIDDEN_KEYS,
    KEEPSAKES_CAP,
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


class IdentityField(unittest.TestCase):
    """v1.7 S2: `adult_form` is optional, str|None only."""

    def test_adult_form_is_optional(self):
        """AC-S2-1: a state holding every _REQUIRED key but no adult_form
        key validates cleanly."""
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
        self.assertNotIn("adult_form", minimal)
        validate(minimal)  # must not raise InvalidState

    def test_default_state_adult_form_defaults_to_none(self):
        state = default_state()
        self.assertIn("adult_form", state)
        self.assertIsNone(state["adult_form"])
        validate(state)

    def test_validate_rejects_nonstr_adult_form(self):
        """AC-S2-2: adult_form that is neither a str nor None raises."""
        for bad in (42, 3.5, True, False, [], {}, ("x",)):
            with self.assertRaises(InvalidState):
                validate(default_state() | {"adult_form": bad})
        # A real str, and None, are both fine.
        validate(default_state() | {"adult_form": "steady"})
        validate(default_state() | {"adult_form": None})


class RitualField(unittest.TestCase):
    """v1.7 S3: `scene` is optional, str|None only."""

    def test_scene_is_optional(self):
        """AC-S3-1: a state holding every _REQUIRED key but no scene key
        validates cleanly."""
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
        self.assertNotIn("scene", minimal)
        validate(minimal)  # must not raise InvalidState

    def test_default_state_scene_defaults_to_none(self):
        state = default_state()
        self.assertIn("scene", state)
        self.assertIsNone(state["scene"])
        validate(state)

    def test_validate_rejects_nonstr_scene(self):
        """AC-S3-2: scene that is neither a str nor None raises."""
        for bad in (42, 3.5, True, False, [], {}, ("x",)):
            with self.assertRaises(InvalidState):
                validate(default_state() | {"scene": bad})
        # A real str, and None, are both fine.
        validate(default_state() | {"scene": "arrival"})
        validate(default_state() | {"scene": None})


class KeepsakesField(unittest.TestCase):
    """v1.8 U-B: `keepsakes` is optional, a within-cap list of strings --
    shape-only, mirroring the `log` branch exactly (catalog membership is
    enforced elsewhere: the append path + the invariant sweep)."""

    def test_keepsakes_is_optional(self):
        """AC-B-1: a state holding every _REQUIRED key but no keepsakes key
        validates cleanly."""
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
        self.assertNotIn("keepsakes", minimal)
        validate(minimal)  # must not raise InvalidState

    def test_default_state_keepsakes_defaults_to_empty_list(self):
        state = default_state()
        self.assertIn("keepsakes", state)
        self.assertEqual(state["keepsakes"], [])
        validate(state)

    def test_validate_rejects_bad_keepsakes(self):
        """AC-B-2: a keepsakes value that is not a within-cap list of
        catalog-string ids raises -- shape only, exactly like `log`."""
        with self.assertRaises(InvalidState):
            validate(default_state() | {"keepsakes": ["x"] * (KEEPSAKES_CAP + 1)})
        with self.assertRaises(InvalidState):
            validate(default_state() | {"keepsakes": [1, 2]})
        with self.assertRaises(InvalidState):
            validate(default_state() | {"keepsakes": "not a list"})
        # A full-but-legal (shape-wise) keepsakes list is fine.
        validate(default_state() | {"keepsakes": ["a", "b"]})


class AmbientField(unittest.TestCase):
    """v1.8 U-C: `ambient` is optional, str|None only -- same discipline as
    `scene`/`adult_form`."""

    def test_ambient_is_optional(self):
        """AC-C-1: a state holding every _REQUIRED key but no ambient key
        validates cleanly."""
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
        self.assertNotIn("ambient", minimal)
        validate(minimal)  # must not raise InvalidState

    def test_default_state_ambient_defaults_to_none(self):
        state = default_state()
        self.assertIn("ambient", state)
        self.assertIsNone(state["ambient"])
        validate(state)

    def test_validate_rejects_nonstr_ambient(self):
        """AC-C-2: ambient that is neither a str nor None raises."""
        for bad in (42, 3.5, True, False, [], {}, ("x",)):
            with self.assertRaises(InvalidState):
                validate(default_state() | {"ambient": bad})
        # A real str, and None, are both fine.
        validate(default_state() | {"ambient": "sunbeam_nap"})
        validate(default_state() | {"ambient": None})


class GoalField(unittest.TestCase):
    """v1.8 U-D: `goal` is optional, str|None only -- an inert passenger,
    same shape discipline as `scene`/`ambient`."""

    def test_goal_is_optional(self):
        """AC-D-1: a state holding every _REQUIRED key but no goal key
        validates cleanly."""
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
        self.assertNotIn("goal", minimal)
        validate(minimal)  # must not raise InvalidState

    def test_default_state_goal_defaults_to_none(self):
        state = default_state()
        self.assertIn("goal", state)
        self.assertIsNone(state["goal"])
        validate(state)

    def test_validate_rejects_nonstr_goal(self):
        """AC-D-2: goal that is neither a str nor None raises."""
        for bad in (42, 3.5, True, False, [], {}, ("x",)):
            with self.assertRaises(InvalidState):
                validate(default_state() | {"goal": bad})
        # A real str, and None, are both fine.
        validate(default_state() | {"goal": "ship the parser refactor"})
        validate(default_state() | {"goal": None})


if __name__ == "__main__":
    unittest.main()
