"""Tests for the pure tool-result classifier."""

import unittest

from lararium import events as E
from lararium.classify import classify, is_check_command


class Classify(unittest.TestCase):
    def test_passing_check_commands_are_wins(self):
        for cmd in (
            "pytest", "python -m pytest tests/", "npm test", "npm run test",
            "go test ./...", "cargo test", "cargo build", "rspec spec/",
            "make", "make check", "bats tests/", "tsc --noEmit", "mypy src",
            "pnpm run lint", "yarn build",
        ):
            self.assertEqual(classify("Bash", cmd, ok=True), E.WIN, cmd)

    def test_failing_check_commands_are_setbacks(self):
        for cmd in ("pytest", "npm test", "go test ./...", "make check"):
            self.assertEqual(classify("Bash", cmd, ok=False), E.SETBACK, cmd)

    def test_routine_commands_are_neutral(self):
        for cmd in ("ls -la", "git status", "cat file.txt", "cd /tmp", "echo hi"):
            self.assertIsNone(classify("Bash", cmd, ok=True), cmd)

    def test_unrelated_failing_command_does_not_trigger_reassurance(self):
        # A failing `grep` (no match) is not a coding setback -> neutral.
        self.assertIsNone(classify("Bash", "grep foo missing.txt", ok=False))

    def test_non_bash_tools_are_neutral(self):
        for tool in ("Read", "Edit", "Write", "Grep", "Glob"):
            self.assertIsNone(classify(tool, None, ok=True), tool)
            self.assertIsNone(classify(tool, "pytest", ok=True), tool)

    def test_missing_command_is_neutral(self):
        self.assertIsNone(classify("Bash", None, ok=True))
        self.assertIsNone(classify("Bash", "", ok=True))

    def test_is_check_command_word_boundaries(self):
        self.assertTrue(is_check_command("make test"))
        self.assertFalse(is_check_command("makedirs everything"))  # not "make"
        self.assertFalse(is_check_command("cmake ."))              # not "make"


if __name__ == "__main__":
    unittest.main()
