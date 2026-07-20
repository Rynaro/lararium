"""Tests for the optional-joy actions (/feed, /play)."""

import os
import tempfile
import unittest
from unittest import mock

from lararium import default_state
from lararium.action import do
from lararium.storage import load, save


class Action(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("LARARIUM_STATE")
        os.environ["LARARIUM_STATE"] = os.path.join(self._dir.name, "state.json")

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("LARARIUM_STATE", None)
        else:
            os.environ["LARARIUM_STATE"] = self._prev
        self._dir.cleanup()

    def test_feed_is_a_penalty_free_delight(self):
        msg = do("feed")
        self.assertIn("Lar", msg)
        state = load()
        self.assertEqual(state["mood"], "happy")
        self.assertGreaterEqual(state["points"], 1)

    def test_play_is_fun(self):
        self.assertIn("Lar", do("play"))
        self.assertEqual(load()["mood"], "happy")

    def test_feed_fulfills_a_pending_wish(self):
        save(default_state() | {"wish": "treat"})
        do("feed")
        self.assertIsNone(load()["wish"])

    def test_unknown_action_is_a_readonly_checkin(self):
        msg = do("bogus")
        self.assertIn("Lar", msg)
        self.assertEqual(load()["bond"], 0)  # unchanged from default


class Scene(unittest.TestCase):
    """v1.7 S3: the `scene` verb is a pure, read-only pull."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("LARARIUM_STATE")
        os.environ["LARARIUM_STATE"] = os.path.join(self._dir.name, "state.json")

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("LARARIUM_STATE", None)
        else:
            os.environ["LARARIUM_STATE"] = self._prev
        self._dir.cleanup()

    def test_scene_verb_is_read_only(self):
        """AC-S3-8: storage.save is never invoked during do("scene")."""
        save(default_state() | {"scene": "arrival"})
        before = load()
        with mock.patch("lararium.action.save") as mocked_save:
            msg = do("scene")
        mocked_save.assert_not_called()
        self.assertTrue(msg)
        self.assertEqual(load(), before)   # the on-disk state is untouched

    def test_scene_verb_no_scene_available(self):
        """AC-S3-9: no scene standing -> a warm no-scene line, never raises."""
        self.assertIsNone(load()["scene"])
        msg = do("scene")
        self.assertTrue(msg)
        self.assertIn("🏛", msg)

    def test_scene_verb_renders_a_standing_scene(self):
        save(default_state() | {"scene": "vigil"})
        msg = do("scene")
        self.assertIn("vigil", msg.lower())


if __name__ == "__main__":
    unittest.main()
