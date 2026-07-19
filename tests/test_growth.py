"""Tests for forward-only life-stage growth."""

import unittest

from lararium import default_state, events as E, transition
from lararium.growth import BOND_THRESHOLDS, apply_growth, stage_for_bond
from lararium.model import STAGES, stage_index


class Growth(unittest.TestCase):
    def test_stage_for_bond_matches_thresholds(self):
        self.assertEqual(stage_for_bond(0), "egg")
        self.assertEqual(stage_for_bond(2), "egg")
        self.assertEqual(stage_for_bond(3), "baby")
        self.assertEqual(stage_for_bond(9), "baby")
        self.assertEqual(stage_for_bond(10), "child")
        self.assertEqual(stage_for_bond(25), "teen")
        self.assertEqual(stage_for_bond(50), "adult")
        self.assertEqual(stage_for_bond(10_000), "adult")

    def test_stage_for_bond_is_monotonic(self):
        last = -1
        for bond in range(0, 120):
            idx = stage_index(stage_for_bond(bond))
            self.assertGreaterEqual(idx, last)
            last = idx

    def test_apply_growth_never_regresses(self):
        # An adult whose bond is (impossibly) low must stay an adult.
        s = default_state() | {"stage": "adult", "bond": 0}
        apply_growth(s)
        self.assertEqual(s["stage"], "adult")

    def test_full_ramp_visits_every_stage_in_order(self):
        s = default_state()
        seen = [s["stage"]]
        # Enough wins (bond +2 each) to sail past the adult threshold.
        for _ in range(30):
            s = transition(s, {"type": E.WIN})
            if s["stage"] != seen[-1]:
                seen.append(s["stage"])
        self.assertEqual(seen, list(STAGES))

    def test_thresholds_cover_every_stage(self):
        self.assertEqual(set(BOND_THRESHOLDS), set(STAGES))


if __name__ == "__main__":
    unittest.main()
