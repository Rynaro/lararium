"""Tests for the optional-joy actions (/feed, /play)."""

import os
import tempfile
import unittest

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


if __name__ == "__main__":
    unittest.main()
