"""Behavioural tests for the pure transition function."""

import unittest

from lararium import cosmetics, default_state, events as E, transition
from lararium.model import MOODS
from lararium.transition import score_mood


class TransitionBehaviour(unittest.TestCase):
    def setUp(self):
        self.s0 = default_state()

    def test_session_start_greets_and_counts(self):
        s = transition(self.s0, {"type": E.SESSION_START})
        self.assertEqual(s["mood"], "curious")
        self.assertEqual(s["sessions"], 1)
        self.assertEqual(s["bond"], 1)
        self.assertEqual(s["last_event"], E.SESSION_START)

    def test_win_celebrates_and_rewards(self):
        s = transition(self.s0, {"type": E.WIN})
        self.assertEqual(s["mood"], "cheering")
        self.assertEqual(s["points"], 3)
        self.assertEqual(s["bond"], 2)
        self.assertEqual(s["milestones"], 1)

    def test_setback_reassures_and_never_punishes(self):
        s = transition(self.s0, {"type": E.SETBACK})
        self.assertEqual(s["mood"], "reassuring")
        # A setback still deepens the bond -- weathered together, never blamed.
        self.assertEqual(s["bond"], self.s0["bond"] + 1)
        self.assertGreaterEqual(s["points"], self.s0["points"])

    def test_long_run_keeps_cozy_company(self):
        s = transition(self.s0, {"type": E.LONG_RUN})
        self.assertEqual(s["mood"], "cozy")

    def test_optional_joys_are_positive(self):
        for etype, mood in ((E.PET, "content"), (E.FEED, "happy"), (E.PLAY, "happy")):
            s = transition(self.s0, {"type": etype})
            self.assertEqual(s["mood"], mood, etype)
            self.assertGreaterEqual(s["points"], self.s0["points"])
            self.assertGreaterEqual(s["bond"], self.s0["bond"])

    def test_idle_settles_to_calm(self):
        excited = transition(self.s0, {"type": E.WIN})
        settled = transition(excited, {"type": E.IDLE})
        self.assertEqual(settled["mood"], "calm")
        # settling mood must not cost any growth
        self.assertGreaterEqual(settled["bond"], excited["bond"])

    def test_unknown_event_is_a_safe_noop(self):
        s = transition(self.s0, {"type": "not_a_real_event"})
        self.assertEqual(s["mood"], "calm")
        self.assertEqual(s["bond"], self.s0["bond"])
        self.assertEqual(s["points"], self.s0["points"])
        self.assertIn(s["mood"], MOODS)

    def test_malformed_events_do_not_raise_or_harm(self):
        for bad in ({}, {"type": None}, {"nope": 1}, "garbage", 42, None):
            s = transition(self.s0, bad)
            self.assertEqual(s["mood"], "calm")
            self.assertEqual(s["bond"], self.s0["bond"])

    def test_spend_reduces_points_but_floors_at_zero(self):
        rich = self.s0 | {"points": 5}
        s = transition(rich, {"type": E.SPEND, "item": "party_hat", "amount": 3})
        self.assertEqual(s["points"], 2)
        self.assertIn("party_hat", s["cosmetics"])
        self.assertEqual(s["mood"], "happy")

    def test_spend_cannot_go_negative_or_add_points(self):
        s = transition(self.s0, {"type": E.SPEND, "amount": 999})
        self.assertEqual(s["points"], 0)
        # a negative "amount" must never become a points gain
        s2 = transition(self.s0 | {"points": 4}, {"type": E.SPEND, "amount": -10})
        self.assertLessEqual(s2["points"], 4)

    def test_transition_does_not_mutate_input(self):
        snapshot = dict(self.s0)
        transition(self.s0, {"type": E.WIN})
        self.assertEqual(self.s0, snapshot)


class Continuity(unittest.TestCase):
    def setUp(self):
        self.s0 = default_state()

    def test_first_session_sets_first_seen(self):
        self.assertIsNone(self.s0["first_seen"])
        s = transition(self.s0, {"type": E.SESSION_START})
        self.assertIsNotNone(s["first_seen"])
        self.assertRegex(s["first_seen"], r"^\d{4}-\d{2}-\d{2}$")

    def test_first_seen_honours_an_explicit_today_override(self):
        s = transition(self.s0, {"type": E.SESSION_START, "today": "2026-01-01"})
        self.assertEqual(s["first_seen"], "2026-01-01")

    def test_non_session_events_never_set_first_seen(self):
        for etype in (E.WIN, E.SETBACK, E.LONG_RUN, E.PET, E.FEED, E.PLAY, E.IDLE):
            s = transition(self.s0, {"type": etype})
            self.assertIsNone(s["first_seen"])


class WishAndEvolution(unittest.TestCase):
    def setUp(self):
        self.s0 = default_state()

    def test_session_start_sets_a_gentle_wish(self):
        self.assertEqual(transition(self.s0, {"type": E.SESSION_START})["wish"], "treat")

    def test_feed_and_play_fulfill_the_wish(self):
        wished = transition(self.s0, {"type": E.SESSION_START})
        self.assertIsNone(transition(wished, {"type": E.FEED})["wish"])
        self.assertIsNone(transition(wished, {"type": E.PLAY})["wish"])

    def test_wish_is_never_a_penalty_if_ignored(self):
        s = transition(self.s0, {"type": E.SESSION_START})  # wish set
        for _ in range(50):
            s = transition(s, {"type": "unknown"})           # ignore it forever
        self.assertEqual(s["wish"], "treat")                 # still just a wish
        self.assertGreaterEqual(s["bond"], 0)                # zero harm

    def test_evolved_flag_is_true_only_on_the_growing_event(self):
        s, saw = self.s0, False
        for _ in range(3):                                   # bond 2,4,6 -> baby at 4
            s = transition(s, {"type": E.WIN})
            if s["evolved"]:
                saw = True
                self.assertEqual(s["stage"], "baby")
        self.assertTrue(saw)
        self.assertFalse(transition(s, {"type": E.PET})["evolved"])  # clears


class CosmeticShop(unittest.TestCase):
    """Story 1/2 (p4-s3-cosmetic-shop): reuse SPEND for buy, add EQUIP."""

    def setUp(self):
        self.s0 = default_state()
        self.item, self.entry = next(iter(cosmetics.CATALOG.items()))

    def test_spend_grants_cosmetic(self):
        """AC-SH-3: affordable + not-yet-owned -> cosmetics contains item."""
        rich = self.s0 | {"points": self.entry["cost"]}
        s = transition(rich, {"type": E.SPEND, "item": self.item, "amount": self.entry["cost"]})
        self.assertIn(self.item, s["cosmetics"])
        self.assertEqual(s["points"], 0)

    def test_spend_unaffordable_is_a_no_op(self):
        """The BUY guard: unaffordable -> points unchanged, nothing granted."""
        poor = self.s0 | {"points": 0}
        s = transition(poor, {"type": E.SPEND, "item": self.item, "amount": self.entry["cost"]})
        self.assertNotIn(self.item, s["cosmetics"])
        self.assertEqual(s["points"], 0)

    def test_spend_does_not_double_charge_an_already_owned_item(self):
        owner = self.s0 | {"points": 99, "cosmetics": [self.item]}
        s = transition(owner, {"type": E.SPEND, "item": self.item, "amount": self.entry["cost"]})
        self.assertEqual(s["points"], 99)              # never charged again
        self.assertEqual(s["cosmetics"].count(self.item), 1)  # never duplicated

    def test_equip_sets_equipped(self):
        """AC-SH-5: owning item + equip(item) -> state.equipped == item."""
        owner = self.s0 | {"cosmetics": [self.item]}
        s = transition(owner, {"type": E.EQUIP, "item": self.item})
        self.assertEqual(s["equipped"], self.item)

    def test_equip_unowned_item_is_ignored(self):
        s = transition(self.s0, {"type": E.EQUIP, "item": self.item})
        self.assertIsNone(s["equipped"])

    def test_cosmetics_never_affect_bond_or_points(self):
        owner = self.s0 | {"cosmetics": [self.item]}
        s = transition(owner, {"type": E.EQUIP, "item": self.item})
        self.assertEqual(s["bond"], owner["bond"])
        self.assertEqual(s["points"], owner["points"])
        self.assertEqual(s["stage"], owner["stage"])


class IdentityField(unittest.TestCase):
    """v1.7 S2: `adult_form` crystallizes only at adulthood."""

    def test_adult_form_absent_before_adulthood(self):
        """AC-S2-6: a non-adult pet's adult_form stays None across a
        non-growth event."""
        s = transition(default_state(), {"type": E.PET})
        self.assertNotEqual(s["stage"], "adult")
        self.assertIsNone(s["adult_form"])


class KeepsakesField(unittest.TestCase):
    """v1.8 U-B: `keepsakes` backfills forward-only, dual discipline."""

    def test_transition_backfills_keepsakes(self):
        """AC-B-12: a pre-v1.8 in-memory state carrying no keepsakes key
        gets a list keepsakes value after transition."""
        pre_v18 = {
            "schema_version": 1, "name": "Lar", "stage": "child", "mood": "calm",
            "bond": 5, "points": 1, "cosmetics": [], "milestones": 1, "sessions": 1,
        }
        self.assertNotIn("keepsakes", pre_v18)
        after = transition(pre_v18, {"type": E.PET})
        self.assertIsInstance(after["keepsakes"], list)

    def test_keepsake_discovered_appends_reveal_line(self):
        """A newly-earned keepsake appends the ONE fixed reveal line to log."""
        earner = default_state() | {"sessions": 0, "milestones": 0}
        after = transition(earner, {"type": E.SESSION_START})  # sessions -> 1
        self.assertIn("first_light", after["keepsakes"])
        self.assertIn("found a little keepsake worth keeping", after["log"])


class AmbientField(unittest.TestCase):
    """v1.8 U-C: `ambient` backfills, but transition NEVER sets it -- only
    `tick` owns the write."""

    def test_transition_backfills_ambient(self):
        """AC-C-13: a pre-v1.8 in-memory state carrying no ambient key gets
        an ambient key after transition."""
        pre_v18 = {
            "schema_version": 1, "name": "Lar", "stage": "child", "mood": "calm",
            "bond": 5, "points": 1, "cosmetics": [], "milestones": 1, "sessions": 1,
        }
        self.assertNotIn("ambient", pre_v18)
        after = transition(pre_v18, {"type": E.PET})
        self.assertIn("ambient", after)
        self.assertIsNone(after["ambient"])

    def test_transition_never_sets_ambient(self):
        """transition only ever backfills `ambient`; it never sets/changes a
        real value -- that is `tick`'s job alone."""
        for etype in E.ALL:
            s = transition(default_state(), {"type": etype})
            self.assertIsNone(s["ambient"])


class GoalField(unittest.TestCase):
    """v1.8 U-D: `goal` backfills, but transition NEVER reads or writes a
    real value -- an inert passenger, only ever touched by action.do("goal")."""

    def test_transition_backfills_goal(self):
        """AC-D-13: a pre-v1.8 in-memory state carrying no goal key gets a
        goal key after transition."""
        pre_v18 = {
            "schema_version": 1, "name": "Lar", "stage": "child", "mood": "calm",
            "bond": 5, "points": 1, "cosmetics": [], "milestones": 1, "sessions": 1,
        }
        self.assertNotIn("goal", pre_v18)
        after = transition(pre_v18, {"type": E.PET})
        self.assertIn("goal", after)
        self.assertIsNone(after["goal"])

    def test_goal_survives_every_event_unchanged(self):
        """A held goal is untouched by every event in the hostile soup --
        only action.do("goal") ever mutates it."""
        holding = default_state() | {"goal": "ship the parser refactor"}
        for etype in E.ALL:
            s = transition(holding, {"type": etype})
            self.assertEqual(s["goal"], "ship the parser refactor")


class BlendedMoodScorer(unittest.TestCase):
    """Story S2: the pinned comfort moods and the blended ambient moods."""

    WARMTHS = range(0, 11)
    CTXS = [None, 0, 40, 74, 75, 100]
    LAST_EVENTS = [None, E.WIN, E.FEED, E.PLAY, E.PET, E.IDLE]

    def _states(self):
        for warmth in self.WARMTHS:
            for last_event in self.LAST_EVENTS:
                yield default_state() | {"session_warmth": warmth, "last_event": last_event}

    def test_win_always_cheers(self):
        """AC-S2-2: a win always cheers, regardless of ambient state/ctx/history."""
        for state in self._states():
            for ctx in self.CTXS:
                self.assertEqual(
                    score_mood(state, {"type": E.WIN, "context_pct": ctx}), "cheering"
                )

    def test_setback_always_reassures(self):
        """AC-S2-3: a setback always reassures, regardless of ambient state."""
        for state in self._states():
            for ctx in self.CTXS:
                self.assertEqual(
                    score_mood(state, {"type": E.SETBACK, "context_pct": ctx}), "reassuring"
                )

    def test_sleepy_is_reachable(self):
        """AC-S2-4: warmth at its cap + idle reaches the once-orphan `sleepy`."""
        capped = default_state() | {"session_warmth": 10}
        self.assertEqual(score_mood(capped, {"type": E.IDLE}), "sleepy")

    def test_score_mood_hostile_context(self):
        """AC-S2-5: a negative/huge/NaN/string context_pct still yields a real mood."""
        state = default_state() | {"session_warmth": 5}
        for ctx in (-5, 10 ** 9, float("nan"), float("inf"), "x", {}, [], None):
            self.assertIn(score_mood(state, {"type": E.IDLE, "context_pct": ctx}), MOODS)

    def test_blended_worked_examples(self):
        """The spec's worked examples, verbatim."""
        d = default_state()
        self.assertEqual(score_mood(d | {"session_warmth": 0}, {"type": E.SESSION_START}), "curious")
        self.assertEqual(score_mood(d | {"session_warmth": 0}, {"type": E.IDLE}), "calm")
        self.assertEqual(score_mood(d | {"session_warmth": 4}, {"type": E.IDLE}), "content")
        self.assertEqual(score_mood(d | {"session_warmth": 7}, {"type": E.IDLE}), "cozy")
        self.assertEqual(score_mood(d | {"session_warmth": 10}, {"type": E.IDLE}), "sleepy")
        self.assertEqual(
            score_mood(d | {"session_warmth": 10}, {"type": E.IDLE, "context_pct": 80}), "sleepy"
        )
        self.assertEqual(score_mood(d | {"session_warmth": 10}, {"type": E.LONG_RUN}), "cozy")
        self.assertEqual(score_mood(d | {"session_warmth": 10}, {"type": E.FEED}), "happy")


if __name__ == "__main__":
    unittest.main()
