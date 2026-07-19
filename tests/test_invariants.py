"""The Phase 0 crown jewel: prove "no decay / no death" holds in code.

These tests drive long, exhaustive event sequences through the engine and assert
that the pet can never be harmed, no matter what it is fed -- including garbage
events. If a future change reintroduces any decay or mortality concept, one of
these fails loudly.
"""

import itertools
import unittest

from lararium import cosmetics, default_state, events as E, transition
from lararium.model import FORBIDDEN_KEYS, MOODS, stage_index, validate

# Every real event, plus deliberately hostile / malformed ones.
HOSTILE = [
    {"type": "unknown"},
    {"type": None},
    {},
    "garbage",
    None,
    42,
    {"type": E.SPEND, "amount": -100},
    {"type": E.SPEND, "amount": "lots"},
    {"type": E.SPEND, "amount": 10 ** 9},
]
EVENT_SOUP = [{"type": t} for t in E.ALL] + HOSTILE


def _assert_safe(case, state):
    validate(state)                                  # always well-formed & safe
    case.assertIn(state["mood"], MOODS)              # mood is never harmful
    case.assertFalse(FORBIDDEN_KEYS & state.keys())  # no health/hunger/death key
    for counter in ("bond", "points", "milestones", "sessions"):
        case.assertGreaterEqual(state[counter], 0)


class NoDecayNoDeath(unittest.TestCase):
    def test_monotonic_and_safe_across_a_long_sequence(self):
        """Bond/milestones/sessions/stage never decrease; the pet is always safe."""
        state = default_state()
        prev = dict(state)
        # A deterministic 3-length product over the whole soup = 6859 steps of
        # every ordering (E.ALL now includes the s3 `equip` event alongside
        # `spend`), with no clock and no randomness anywhere.
        for combo in itertools.product(EVENT_SOUP, repeat=3):
            for event in combo:
                state = transition(state, event)
                _assert_safe(self, state)
                self.assertGreaterEqual(state["bond"], prev["bond"])
                self.assertGreaterEqual(state["milestones"], prev["milestones"])
                self.assertGreaterEqual(state["sessions"], prev["sessions"])
                self.assertGreaterEqual(
                    stage_index(state["stage"]), stage_index(prev["stage"])
                )
                # first_seen: absent/null forever until the first real
                # session_start, then frozen -- never reverts to null, never
                # changes value once set, across all 6,859 hostile steps.
                if prev.get("first_seen") is not None:
                    self.assertEqual(state["first_seen"], prev["first_seen"])
                prev = dict(state)

    def test_no_single_event_can_reduce_bond_or_kill(self):
        # Start from a grown, bonded pet and confirm no event harms it.
        base = default_state() | {"stage": "adult", "bond": 60, "points": 50}
        for event in EVENT_SOUP:
            after = transition(base, event)
            self.assertGreaterEqual(after["bond"], base["bond"])
            self.assertEqual(after["stage"], "adult")   # cannot un-grow
            _assert_safe(self, after)

    def test_relentless_neglect_never_harms(self):
        """The pet is only ever given IDLE (the closest thing to 'ignored')."""
        state = default_state()
        for _ in range(1000):
            state = transition(state, {"type": E.IDLE})
        self.assertGreaterEqual(state["bond"], 0)
        self.assertEqual(state["mood"], "calm")
        _assert_safe(self, state)

    def test_there_is_no_reachable_death_or_sickness_state(self):
        # Structural: the mood vocabulary itself contains no harmful state.
        harmful = {"sick", "dead", "dying", "sad", "angry", "hungry", "neglected"}
        self.assertEqual(harmful & set(MOODS), set())


class ContinuityIsWriteOnce(unittest.TestCase):
    def test_first_seen_is_write_once(self):
        """Once stamped, `first_seen` must survive EVERY later event -- real,
        hostile, and malformed -- including another session_start with a
        different date. It is an origin marker, not a value anything may
        overwrite."""
        state = default_state()
        first = transition(state, {"type": E.SESSION_START, "today": "2020-01-01"})
        self.assertEqual(first["first_seen"], "2020-01-01")

        later = first
        for event in EVENT_SOUP:
            later = transition(later, event)
            self.assertEqual(later["first_seen"], "2020-01-01")

        # Even a fresh session_start carrying a different date must not
        # overwrite the original stamp.
        again = transition(first, {"type": E.SESSION_START, "today": "2099-12-31"})
        self.assertEqual(again["first_seen"], "2020-01-01")


class CosmeticsNeverAffectGrowth(unittest.TestCase):
    """AC-SH-7: the cosmetic shop is provably decorative-only."""

    def test_cosmetics_never_affect_growth(self):
        """Two pets, identical except one owns and equips EVERY cosmetic in
        the catalog. Driving the exact same event sequence through both must
        leave bond, stage, milestones, and sessions identical -- proving
        cosmetics/equipped carry zero weight in growth math."""
        plain = default_state()
        decked = default_state()
        # Grant ownership directly (bypassing points -- this test is about
        # growth-immunity, not affordability) and equip one of them.
        decked["cosmetics"] = list(cosmetics.CATALOG)
        decked["equipped"] = next(iter(cosmetics.CATALOG))
        validate(decked)

        sequence = [{"type": t} for t in E.ALL] * 5  # a long, repeated real sequence
        for event in sequence:
            plain = transition(plain, event)
            decked = transition(decked, event)
            self.assertEqual(plain["bond"], decked["bond"])
            self.assertEqual(plain["stage"], decked["stage"])
            self.assertEqual(plain["milestones"], decked["milestones"])
            self.assertEqual(plain["sessions"], decked["sessions"])

    def test_equip_never_grants_ownership(self):
        """Equipping an item the pet does not own is a safe no-op."""
        state = default_state()
        item = next(iter(cosmetics.CATALOG))
        s = transition(state, {"type": E.EQUIP, "item": item})
        self.assertIsNone(s["equipped"])
        self.assertNotIn(item, s["cosmetics"])


if __name__ == "__main__":
    unittest.main()
