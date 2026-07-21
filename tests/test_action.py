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


class Keepsakes(unittest.TestCase):
    """v1.8 U-B: the `keepsakes` verb is a pure, read-only pull."""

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

    def test_keepsakes_verb_is_read_only(self):
        """AC-B-13: storage.save is never invoked during do("keepsakes")."""
        save(default_state() | {"keepsakes": ["first_light"]})
        before = load()
        with mock.patch("lararium.action.save") as mocked_save:
            msg = do("keepsakes")
        mocked_save.assert_not_called()
        self.assertTrue(msg)
        self.assertEqual(load(), before)   # the on-disk state is untouched

    def test_keepsakes_verb_none_found_yet(self):
        """No keepsakes yet -> a warm, never-raising empty line."""
        self.assertEqual(load()["keepsakes"], [])
        msg = do("keepsakes")
        self.assertTrue(msg)
        self.assertIn("🗝", msg)

    def test_keepsakes_verb_renders_a_found_keepsake(self):
        save(default_state() | {"keepsakes": ["first_light"]})
        msg = do("keepsakes")
        self.assertIn("quiet morning", msg)


class Goal(unittest.TestCase):
    """v1.8 U-D: the `goal` verb -- show / set / done / clear, a direct
    state.json write that never goes through `transition`."""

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

    def test_goal_show_with_no_argument_is_read_only(self):
        save(default_state() | {"goal": "ship the parser refactor"})
        before = load()
        with mock.patch("lararium.action.save") as mocked_save:
            msg = do("goal")
        mocked_save.assert_not_called()
        self.assertIn("ship the parser refactor", msg)
        self.assertEqual(load(), before)

    def test_goal_show_when_none_held(self):
        msg = do("goal")
        self.assertTrue(msg)
        self.assertIsNone(load()["goal"])

    def test_goal_set_is_state_only(self):
        """AC-D-9: action.do("goal", text) saves state.goal == text."""
        do("goal", "ship the parser refactor")
        self.assertEqual(load()["goal"], "ship the parser refactor")

    def test_goal_done_clears_growth_neutral(self):
        """AC-D-10: action.do("goal", "done") clears goal to None AND
        touches zero growth counters (OPEN-4)."""
        save(default_state() | {"goal": "ship the parser refactor", "bond": 12, "points": 3})
        before = load()
        do("goal", "done")
        after = load()
        self.assertIsNone(after["goal"])
        self.assertEqual(after["bond"], before["bond"])
        self.assertEqual(after["points"], before["points"])
        self.assertEqual(after["milestones"], before["milestones"])
        self.assertEqual(after["sessions"], before["sessions"])
        self.assertEqual(after["stage"], before["stage"])

    def test_goal_clear_is_not_framed_as_loss(self):
        """AC-D-11: the resulting message for a clear, or a replace over an
        existing goal, contains no BANNED_FLAVOR token."""
        # Mirrors tests/test_invariants.py::BANNED_FLAVOR (kept local here to
        # avoid a cross-test-file import under `unittest discover`'s flat
        # module namespace).
        BANNED_FLAVOR = {
            "neglect", "mistake", "regret", "fail", "failed", "behind", "lost",
            "missed", "should", "sorry", "sick", "dead", "dying",
        }

        save(default_state() | {"goal": "ship the parser refactor"})
        clear_msg = do("goal", "clear").lower()
        for banned in BANNED_FLAVOR:
            self.assertNotIn(banned, clear_msg, banned)
        self.assertIsNone(load()["goal"])

        save(default_state() | {"goal": "ship the parser refactor"})
        replace_msg = do("goal", "write the docs").lower()
        for banned in BANNED_FLAVOR:
            self.assertNotIn(banned, replace_msg, banned)
        self.assertEqual(load()["goal"], "write the docs")

    def test_goal_text_is_capped(self):
        from lararium.action import GOAL_CAP

        long_text = "x" * (GOAL_CAP + 50)
        do("goal", long_text)
        self.assertEqual(len(load()["goal"]), GOAL_CAP)


if __name__ == "__main__":
    unittest.main()
