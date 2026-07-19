"""Tests for the hook entrypoint: event mapping (pure) + one full round-trip."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

from lararium import events as E
from lararium.hook import _event_for


class EventMapping(unittest.TestCase):
    def test_session_start(self):
        self.assertEqual(
            _event_for({"hook_event_name": "SessionStart"}), {"type": E.SESSION_START}
        )

    def test_session_end_settles_calm(self):
        self.assertEqual(
            _event_for({"hook_event_name": "SessionEnd"}), {"type": E.IDLE}
        )

    def test_compact_source_does_not_regreet(self):
        self.assertIsNone(
            _event_for({"hook_event_name": "SessionStart", "source": "compact"})
        )

    def test_posttooluse_passing_check_is_win(self):
        payload = {
            "hook_event_name": "PostToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "pytest -q"},
            "tool_output": {"stdout": "ok", "exit_code": 0},  # verified schema
        }
        self.assertEqual(_event_for(payload), {"type": E.WIN})

    def test_posttooluse_nonzero_exit_is_setback(self):
        payload = {
            "hook_event_name": "PostToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "make check"},
            "tool_output": {"exit_code": 1},
        }
        self.assertEqual(_event_for(payload), {"type": E.SETBACK})

    def test_tool_response_fallback_still_works(self):
        # Belt-and-suspenders: if a build sends tool_response instead, we cope.
        payload = {
            "hook_event_name": "PostToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "npm test"},
            "tool_response": {"exit_code": 0},
        }
        self.assertEqual(_event_for(payload), {"type": E.WIN})

    def test_routine_tools_and_garbage_are_neutral(self):
        for payload in (
            {"hook_event_name": "PostToolUse", "tool_name": "Read"},
            {"hook_event_name": "PostToolUse", "tool_name": "Bash",
             "tool_input": {"command": "ls"}, "tool_output": {"exit_code": 0}},
            {"hook_event_name": "Stop"},
            {},
            {"hook_event_name": "PostToolUse"},
        ):
            self.assertIsNone(_event_for(payload), payload)


class HookRoundTrip(unittest.TestCase):
    """Drive the real CLI (subprocess) with a temp state file."""

    def _run(self, payload, state_path):
        env = dict(os.environ)
        env["LARARIUM_STATE"] = state_path
        env["PYTHONPATH"] = os.path.join(os.path.dirname(__file__), "..", "src")
        proc = subprocess.run(
            [sys.executable, "-m", "lararium.hook"],
            input=json.dumps(payload), text=True, capture_output=True, env=env,
        )
        self.assertEqual(proc.returncode, 0)          # ALWAYS non-blocking
        self.assertEqual(proc.stdout, "")             # prints nothing
        return proc

    def test_a_win_persists_and_grows_the_pet(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "state.json")
            self._run(
                {"hook_event_name": "PostToolUse", "tool_name": "Bash",
                 "tool_input": {"command": "pytest"},
                 "tool_output": {"exit_code": 0}},
                path,
            )
            with open(path) as fh:
                state = json.load(fh)
            self.assertEqual(state["mood"], "cheering")
            self.assertEqual(state["milestones"], 1)
            self.assertGreater(state["bond"], 0)

    def test_garbage_stdin_never_crashes(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "state.json")
            env = dict(os.environ)
            env["LARARIUM_STATE"] = path
            env["PYTHONPATH"] = os.path.join(os.path.dirname(__file__), "..", "src")
            proc = subprocess.run(
                [sys.executable, "-m", "lararium.hook"],
                input="}{ not json", text=True, capture_output=True, env=env,
            )
            self.assertEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()
