"""Tests for corruption-safe, atomic persistence."""

import json
import os
import tempfile
import unittest

from lararium import default_state, load, save, transition
from lararium.model import InvalidState


class Storage(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._dir.name, "nested", "state.json")

    def tearDown(self):
        self._dir.cleanup()

    def test_round_trip(self):
        state = transition(default_state(), {"type": "win"})
        save(state, self.path)
        self.assertEqual(load(self.path), state)

    def test_load_missing_file_returns_default(self):
        self.assertEqual(load(self.path), default_state())

    def test_load_corrupt_json_returns_default(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write("{ this is not valid json ]]")
        self.assertEqual(load(self.path), default_state())

    def test_load_valid_json_but_unsafe_state_returns_default(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump({"schema_version": 1, "health": 0}, handle)  # forbidden key
        self.assertEqual(load(self.path), default_state())

    def test_save_rejects_invalid_state(self):
        with self.assertRaises(InvalidState):
            save({"not": "a pet"}, self.path)

    def test_save_leaves_no_temp_files_behind(self):
        save(default_state(), self.path)
        leftovers = [f for f in os.listdir(os.path.dirname(self.path))
                     if f.startswith(".state-")]
        self.assertEqual(leftovers, [])

    def test_save_is_atomic_replace_not_partial(self):
        # An existing good file must remain valid even if we save over it.
        save(default_state(), self.path)
        grown = transition(load(self.path), {"type": "session_start"})
        save(grown, self.path)
        self.assertEqual(load(self.path), grown)

    def _write_pre_phase4_state(self):
        # The pre-Phase-4 on-disk shape: every _REQUIRED key, but no
        # `first_seen` key at all (that field did not exist yet).
        old_state = {
            "schema_version": 1,
            "name": "Lar",
            "stage": "child",
            "mood": "calm",
            "bond": 12,
            "points": 4,
            "cosmetics": [],
            "milestones": 2,
            "sessions": 5,
        }
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(old_state, handle)
        return old_state

    def test_load_preserves_existing_bond(self):
        old_state = self._write_pre_phase4_state()
        loaded = load(self.path)
        self.assertEqual(loaded["bond"], old_state["bond"])

    def test_load_preserves_existing_stage(self):
        old_state = self._write_pre_phase4_state()
        loaded = load(self.path)
        self.assertEqual(loaded["stage"], old_state["stage"])

    def test_load_backfills_first_seen_as_none_for_old_file(self):
        self._write_pre_phase4_state()
        loaded = load(self.path)
        self.assertIn("first_seen", loaded)
        self.assertIsNone(loaded["first_seen"])

    def test_load_backfills_equipped_as_none_for_old_file(self):
        old_state = self._write_pre_phase4_state()  # no `equipped` key at all
        loaded = load(self.path)
        self.assertIn("equipped", loaded)
        self.assertIsNone(loaded["equipped"])
        # and every pre-existing field is read back unchanged
        self.assertEqual(loaded["bond"], old_state["bond"])
        self.assertEqual(loaded["stage"], old_state["stage"])

    def test_load_preserves_bond_without_ambient(self):
        """AC-S1-7: a pre-v1.5 file with bond > 0 and no ambient fields loads
        intact -- bond is untouched and the ambient fields backfill neutrally."""
        old_state = self._write_pre_phase4_state()  # bond 12, no ambient fields
        loaded = load(self.path)
        self.assertEqual(loaded["bond"], old_state["bond"])
        self.assertEqual(loaded["stage"], old_state["stage"])
        # The v1.5 fields appear at their neutral, decay-free defaults.
        self.assertEqual(loaded["session_warmth"], 0)
        self.assertEqual(loaded["presence"], 0)
        self.assertEqual(loaded["log"], [])
        self.assertIsNone(loaded["last_observed_at"])

    def test_backfills_adult_form(self):
        """AC-X-2: a pre-v1.7 state.json lacking adult_form loads with it None."""
        self._write_pre_phase4_state()  # no adult_form key at all
        loaded = load(self.path)
        self.assertIn("adult_form", loaded)
        self.assertIsNone(loaded["adult_form"])

    def test_backfills_scene(self):
        """AC-X-3: a pre-v1.7 state.json lacking scene loads with it None."""
        self._write_pre_phase4_state()  # no scene key at all
        loaded = load(self.path)
        self.assertIn("scene", loaded)
        self.assertIsNone(loaded["scene"])

    def test_v17_backfill_preserves_existing_fields(self):
        """AC-X-4: a pre-v1.7 state.json with bond=42 and no v1.7 fields
        loads with bond unchanged."""
        old_state = {
            "schema_version": 1, "name": "Lar", "stage": "teen", "mood": "calm",
            "bond": 42, "points": 4, "cosmetics": [], "milestones": 2, "sessions": 5,
        }
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(old_state, handle)
        loaded = load(self.path)
        self.assertEqual(loaded["bond"], 42)
        self.assertEqual(loaded["stage"], "teen")
        self.assertIsNone(loaded["adult_form"])
        self.assertIsNone(loaded["scene"])

    def test_load_backfills_keepsakes(self):
        """AC-B-11: a pre-v1.8 state.json carrying no keepsakes key loads
        with the bond value unchanged from the file, and keepsakes appears
        at its neutral, empty default."""
        old_state = self._write_pre_phase4_state()  # no keepsakes key at all
        loaded = load(self.path)
        self.assertIn("keepsakes", loaded)
        self.assertEqual(loaded["keepsakes"], [])
        self.assertEqual(loaded["bond"], old_state["bond"])
        self.assertEqual(loaded["stage"], old_state["stage"])

    def test_load_backfills_ambient(self):
        """AC-C-12: a pre-v1.8 state.json carrying no ambient key loads
        with the loaded ambient value None."""
        old_state = self._write_pre_phase4_state()  # no ambient key at all
        loaded = load(self.path)
        self.assertIn("ambient", loaded)
        self.assertIsNone(loaded["ambient"])
        self.assertEqual(loaded["bond"], old_state["bond"])

    def test_load_backfills_goal(self):
        """AC-D-12: a pre-v1.8 state.json carrying no goal key loads with
        the loaded goal value None."""
        old_state = self._write_pre_phase4_state()  # no goal key at all
        loaded = load(self.path)
        self.assertIn("goal", loaded)
        self.assertIsNone(loaded["goal"])
        self.assertEqual(loaded["bond"], old_state["bond"])


if __name__ == "__main__":
    unittest.main()
