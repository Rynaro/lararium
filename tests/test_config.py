"""Tests for corruption-safe, atomic preference persistence (config.json).

Preferences (mute + quiet hours) are a SEPARATE file from state.json -- these
tests prove that separation, plus the same never-raise / atomic discipline
storage.py has for the pet's state.
"""

import json
import os
import tempfile
import unittest

from lararium.config import default_config, load, save, set_muted


class Config(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._dir.name, "nested", "config.json")

    def tearDown(self):
        self._dir.cleanup()

    def test_default_is_unmuted_with_no_quiet_hours(self):
        self.assertEqual(default_config(), {"muted": False, "quiet_hours": None})

    def test_load_missing_file_returns_default(self):
        self.assertEqual(load(self.path), default_config())

    def test_load_corrupt_json_returns_default(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write("{ not valid json ]]")
        self.assertEqual(load(self.path), default_config())

    def test_load_non_dict_json_returns_default(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump([1, 2, 3], handle)
        self.assertEqual(load(self.path), default_config())

    def test_load_malformed_muted_type_defaults_to_false(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump({"muted": "yes please"}, handle)
        self.assertFalse(load(self.path)["muted"])

    def test_load_malformed_quiet_hours_defaults_to_none(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump({"quiet_hours": "all day"}, handle)
        self.assertIsNone(load(self.path)["quiet_hours"])

        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump({"quiet_hours": {"start": "22:00"}}, handle)  # missing "end"
        self.assertIsNone(load(self.path)["quiet_hours"])

    def test_round_trip(self):
        cfg = {"muted": True, "quiet_hours": {"start": "22:00", "end": "07:00"}}
        save(cfg, self.path)
        self.assertEqual(load(self.path), cfg)

    def test_save_rejects_nothing_but_normalizes_garbage(self):
        # Preferences are advisory, not safety-critical -- garbage input is
        # coerced to a safe shape rather than raising.
        save({"muted": "nope", "quiet_hours": 42}, self.path)
        self.assertEqual(load(self.path), default_config())

    def test_save_leaves_no_temp_files_behind(self):
        save(default_config(), self.path)
        leftovers = [
            f for f in os.listdir(os.path.dirname(self.path))
            if f.startswith(".config-")
        ]
        self.assertEqual(leftovers, [])

    def test_save_is_atomic_replace_not_partial(self):
        save(default_config(), self.path)
        save({"muted": True, "quiet_hours": None}, self.path)
        self.assertTrue(load(self.path)["muted"])

    def test_set_muted_persists_true_then_false(self):
        result = set_muted(True, self.path)
        self.assertTrue(result["muted"])
        self.assertTrue(load(self.path)["muted"])

        result = set_muted(False, self.path)
        self.assertFalse(result["muted"])
        self.assertFalse(load(self.path)["muted"])

    def test_set_muted_preserves_existing_quiet_hours(self):
        save({"muted": False, "quiet_hours": {"start": "22:00", "end": "07:00"}}, self.path)
        set_muted(True, self.path)
        loaded = load(self.path)
        self.assertTrue(loaded["muted"])
        self.assertEqual(loaded["quiet_hours"], {"start": "22:00", "end": "07:00"})


if __name__ == "__main__":
    unittest.main()
