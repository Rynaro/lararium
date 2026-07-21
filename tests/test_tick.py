"""Tests for the pure "soft tick": additive-only, capped, hostile-safe.

The whole point of the tick is that time can only ever *add* ambient warmth --
never take it away. These tests fence that contract hard, because a tick that
subtracted a field with elapsed would be decay, which this project bans.
"""

import copy
import math
import unittest

from lararium import default_state, validate
from lararium.model import PRESENCE_CAP, SESSION_WARMTH_CAP
from lararium.tick import (
    AMBIENT_MOMENTS,
    MAX_ELAPSED_SECONDS,
    TICK_UNIT_SECONDS,
    _coerce_elapsed,
    _pick,
    tick,
)

# Every way a wall-clock delta could arrive malformed at an entrypoint.
HOSTILE_ELAPSED = [
    -1, -10 ** 9, None, float("nan"), float("inf"), float("-inf"),
    "x", {}, [], 10 ** 12, True, False,
]


class TickPurityAndSafety(unittest.TestCase):
    def setUp(self):
        self.s0 = default_state()
        self.warm = default_state() | {"session_warmth": 3, "presence": 50}

    def test_idempotent_at_zero_elapsed(self):
        """tick(s, 0) is deep-equal to s -- zero units changes nothing."""
        for state in (self.s0, self.warm, default_state() | {"session_warmth": 7, "presence": 200}):
            self.assertEqual(tick(state, 0), state)

    def test_hostile_elapsed_never_subtracts(self):
        """AC-S1-1: no ambient field is ever less than its input value, for any
        negative/None/NaN/inf/string/huge elapsed -- and tick never raises."""
        for elapsed in HOSTILE_ELAPSED:
            out = tick(self.warm, elapsed)          # must not raise
            self.assertGreaterEqual(out["session_warmth"], self.warm["session_warmth"], elapsed)
            self.assertGreaterEqual(out["presence"], self.warm["presence"], elapsed)

    def test_tick_caps_ambient(self):
        """AC-S1-3: session_warmth <= cap, presence <= cap, both >= 0 -- always."""
        # A huge single tick over-fills warmth; it must clamp, never overflow.
        out = tick(self.s0, 10 ** 9)
        self.assertLessEqual(out["session_warmth"], SESSION_WARMTH_CAP)
        self.assertGreaterEqual(out["session_warmth"], 0)
        # Repeated huge ticks keep warmth pinned at its cap, never past it.
        state = self.s0
        for _ in range(50):
            state = tick(state, MAX_ELAPSED_SECONDS)
            self.assertLessEqual(state["session_warmth"], SESSION_WARMTH_CAP)
            self.assertLessEqual(state["presence"], PRESENCE_CAP)
        self.assertEqual(state["session_warmth"], SESSION_WARMTH_CAP)
        # presence caps too, even started just below the ceiling.
        near = default_state() | {"presence": PRESENCE_CAP - 5}
        self.assertEqual(tick(near, 10 ** 9)["presence"], PRESENCE_CAP)

    def test_tick_does_not_mutate_input(self):
        """AC-S1-10: the caller's original state object is untouched."""
        snapshot = copy.deepcopy(self.warm)
        tick(self.warm, MAX_ELAPSED_SECONDS)
        self.assertEqual(self.warm, snapshot)

    def test_tick_is_deterministic(self):
        """No clock, no randomness: two identical calls yield identical output."""
        self.assertEqual(tick(self.warm, 1234), tick(self.warm, 1234))


class CoerceElapsed(unittest.TestCase):
    def test_never_returns_negative(self):
        for elapsed in HOSTILE_ELAPSED + [0, 1, 299, 300, 3599, 3600]:
            self.assertGreaterEqual(_coerce_elapsed(elapsed), 0, elapsed)

    def test_clamps_to_max(self):
        self.assertEqual(_coerce_elapsed(10 ** 12), MAX_ELAPSED_SECONDS)
        self.assertEqual(_coerce_elapsed(MAX_ELAPSED_SECONDS + 1), MAX_ELAPSED_SECONDS)

    def test_nan_and_inf_collapse_to_zero(self):
        for elapsed in (float("nan"), float("inf"), float("-inf")):
            self.assertEqual(_coerce_elapsed(elapsed), 0)
            self.assertFalse(math.isnan(_coerce_elapsed(elapsed)))

    def test_one_unit_is_tick_unit_seconds(self):
        # Exactly one unit of warmth arrives after TICK_UNIT_SECONDS.
        just_under = tick(default_state(), TICK_UNIT_SECONDS - 1)
        exactly_one = tick(default_state(), TICK_UNIT_SECONDS)
        self.assertEqual(just_under["session_warmth"], 0)
        self.assertEqual(exactly_one["session_warmth"], 1)


class TickIsClean(unittest.TestCase):
    def test_tick_result_validates(self):
        validate(tick(default_state(), MAX_ELAPSED_SECONDS))


class AmbientField(unittest.TestCase):
    """v1.8 U-C: ambient advances ONLY via a real credited gap."""

    def test_tick_idempotent_at_zero_sets_no_ambient(self):
        """AC-C-3: tick(state, 0) is deep-equal to the input, for any valid
        (already fully-shaped) pet state -- `ambient` is never set, never
        even backfilled, at zero elapsed. A truly minimal pre-v1.5 shape
        (which pre-existingly always gains `session_warmth`/`presence`,
        unrelated to v1.8) still never gains `ambient` at elapsed 0."""
        for state in (default_state(), default_state() | {"ambient": "sunbeam_nap"}):
            self.assertEqual(tick(state, 0), state)
        minimal = {
            "schema_version": 1, "name": "Lar", "stage": "egg", "mood": "calm",
            "bond": 0, "points": 0, "cosmetics": [], "milestones": 0, "sessions": 0,
        }
        self.assertNotIn("ambient", tick(minimal, 0))

    def test_ambient_set_only_when_units_credit(self):
        """A real elapsed gap sets a known ambient moment; anything under
        one tick unit sets none."""
        just_under = tick(default_state(), TICK_UNIT_SECONDS - 1)
        self.assertIsNone(just_under["ambient"])
        exactly_one = tick(default_state(), TICK_UNIT_SECONDS)
        self.assertIn(exactly_one["ambient"], AMBIENT_MOMENTS)

    def test_pick_is_pure_and_deterministic(self):
        self.assertEqual(_pick(5, 1), _pick(5, 1))
        self.assertIn(_pick(5, 1), range(len(AMBIENT_MOMENTS)))


if __name__ == "__main__":
    unittest.main()
