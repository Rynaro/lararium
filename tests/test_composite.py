"""Tests for the pure composite-state substrate (S1)."""

import unittest

from lararium import composite, default_state, events as E


class CompositeBuckets(unittest.TestCase):
    def test_stance_settling_for_early_stages(self):
        for stage in ("egg", "baby"):
            state = default_state() | {"stage": stage}
            self.assertEqual(composite.derive(state)["stance"], "settling")

    def test_stance_growing_for_child_and_teen(self):
        for stage in ("child", "teen"):
            state = default_state() | {"stage": stage}
            self.assertEqual(composite.derive(state)["stance"], "growing")

    def test_stance_reflects_adult_variant(self):
        highflyer = default_state() | {"stage": "adult", "milestones": 10, "sessions": 1}
        nightowl = default_state() | {"stage": "adult", "milestones": 1, "sessions": 10}
        bonded = default_state() | {"stage": "adult", "bond": 90, "milestones": 3, "sessions": 3}
        steady = default_state() | {"stage": "adult", "milestones": 1, "sessions": 1}
        self.assertEqual(composite.derive(highflyer)["stance"], "spirited")
        self.assertEqual(composite.derive(nightowl)["stance"], "steady")
        self.assertEqual(composite.derive(bonded)["stance"], "bonded")
        self.assertEqual(composite.derive(steady)["stance"], "steady")

    def test_adult_variant_long_presence_settles_toward_nightowl(self):
        """Roadmap-deferred 'presence-heavy' nightowl tuning, folded in without
        a new field: a long-presence, otherwise-balanced adult reads as
        nightowl even when sessions == milestones."""
        long_presence = default_state() | {
            "stage": "adult", "milestones": 2, "sessions": 2, "presence": 500,
        }
        self.assertEqual(composite.adult_variant(long_presence), "nightowl")

    def test_focus_buckets_follow_warm_mood_boundaries(self):
        cases = [(0, "fresh"), (2, "fresh"), (3, "warming"), (5, "warming"),
                 (6, "settled"), (8, "settled"), (9, "deep"), (10, "deep")]
        for warmth, expected in cases:
            state = default_state() | {"session_warmth": warmth}
            self.assertEqual(composite.derive(state)["focus"], expected, warmth)

    def test_curiosity_buckets_by_last_event(self):
        cases = [
            (E.SESSION_START, "wondering"),
            (E.WIN, "attentive"),
            (E.LONG_RUN, "attentive"),
            (E.FEED, "content"),
            (E.PLAY, "content"),
            (E.PET, "content"),
            (E.SETBACK, "restful"),
            (None, "restful"),
        ]
        for last_event, expected in cases:
            state = default_state() | {"last_event": last_event}
            self.assertEqual(composite.derive(state)["curiosity"], expected, last_event)

    def test_affinity_buckets_by_bond(self):
        cases = [(0, "acquainted"), (9, "acquainted"), (10, "companionable"),
                 (24, "companionable"), (25, "close"), (49, "close"),
                 (50, "inseparable"), (99, "inseparable")]
        for bond, expected in cases:
            state = default_state() | {"bond": bond}
            self.assertEqual(composite.derive(state)["affinity"], expected, bond)

    def test_affinity_top_bucket(self):
        """AC-S1-8: bond >= 50 -> affinity == 'inseparable'."""
        for bond in (50, 51, 99, 1000):
            state = default_state() | {"bond": bond}
            self.assertEqual(composite.derive(state)["affinity"], "inseparable", bond)

    def test_ritual_available_reflects_scene(self):
        self.assertFalse(composite.derive(default_state())["ritual_available"])
        self.assertTrue(
            composite.derive(default_state() | {"scene": "arrival"})["ritual_available"]
        )

    # --- v1.8 U-A: expression widening (new adult personas) -----------------
    def test_variant_stance_values_in_stances(self):
        """AC-A-1: every composite._VARIANT_STANCE value is a member of STANCES."""
        for persona, stance in composite._VARIANT_STANCE.items():
            self.assertIn(stance, composite.STANCES, persona)

    def test_stance_reflects_artisan_variant(self):
        """A long, matched history of wins and sessions reads as "artisan"
        (stance "focused") -- a new, rare persona carved out of the
        pre-v1.8 default "steady" fallthrough zone."""
        artisan = default_state() | {"stage": "adult", "milestones": 6, "sessions": 6}
        self.assertEqual(composite.adult_variant(artisan), "artisan")
        self.assertEqual(composite.derive(artisan)["stance"], "focused")

    def test_artisan_does_not_shadow_existing_steady_fixture(self):
        """The pre-v1.8 pinned "steady" fixture (milestones=1, sessions=1)
        must still resolve to "steady", not "artisan"."""
        steady = default_state() | {"stage": "adult", "milestones": 1, "sessions": 1}
        self.assertEqual(composite.adult_variant(steady), "steady")


class CompositePurity(unittest.TestCase):
    def test_composite_is_clockless(self):
        """AC-S1-9: the composite module namespace imports neither time nor random."""
        self.assertNotIn("time", vars(composite))
        self.assertNotIn("random", vars(composite))

    def test_derive_does_not_mutate_input(self):
        state = default_state()
        snapshot = dict(state)
        composite.derive(state)
        self.assertEqual(state, snapshot)

    def test_derive_returns_a_fresh_dict_each_call(self):
        state = default_state()
        first = composite.derive(state)
        first["stance"] = "mutated"
        second = composite.derive(state)
        self.assertNotEqual(second["stance"], "mutated")


if __name__ == "__main__":
    unittest.main()
