"""The Phase 0 crown jewel: prove "no decay / no death" holds in code.

These tests drive long, exhaustive event sequences through the engine and assert
that the pet can never be harmed, no matter what it is fed -- including garbage
events. If a future change reintroduces any decay or mortality concept, one of
these fails loudly.
"""

import itertools
import unittest

from lararium import cosmetics, default_state, events as E, transition
from lararium.model import FORBIDDEN_KEYS, LOG_CAP, MOODS, stage_index, validate
from lararium.tick import MAX_ELAPSED_SECONDS, tick
from lararium.transition import score_mood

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

# Every way a wall-clock delta could arrive at a tick, benign and hostile alike.
ELAPSED_SOUP = [
    -1, 0, 1, 299, 300, 3599, 3600, 10 ** 9, -10 ** 9, 10 ** 12,
    None, float("nan"), float("inf"), float("-inf"), "x", {}, [], True, False,
]

# The guilt/regret vocabulary the flavor log must NEVER smuggle in.
BANNED_FLAVOR = {
    "neglect", "mistake", "regret", "fail", "failed", "behind", "lost",
    "missed", "should", "sorry", "sick", "dead", "dying",
}

# The harmful moods the scorer must never emit (mirrors the vocab guarantee).
HARMFUL_MOODS = {"sick", "dead", "dying", "sad", "angry", "hungry", "neglected"}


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


class SoftTickIsDecayFree(unittest.TestCase):
    """v1.5 S1: the pull-based tick can only ever add ambient warmth."""

    def _states(self):
        return [
            default_state(),
            default_state() | {"session_warmth": 4, "presence": 120},
            default_state() | {"stage": "adult", "bond": 60, "session_warmth": 9, "presence": 900},
            # A minimal pre-v1.5 shape carrying none of the ambient fields.
            {"schema_version": 1, "name": "Lar", "stage": "egg", "mood": "calm",
             "bond": 0, "points": 0, "cosmetics": [], "milestones": 0, "sessions": 0},
        ]

    def test_tick_never_decreases_ambient(self):
        """AC-S1-4: no ambient field decreases under any tick, for any elapsed."""
        for state in self._states():
            before_w = state.get("session_warmth", 0) or 0
            before_p = state.get("presence", 0) or 0
            for elapsed in ELAPSED_SOUP:
                out = tick(state, elapsed)             # never raises
                self.assertGreaterEqual(out["session_warmth"], before_w, elapsed)
                self.assertGreaterEqual(out["presence"], before_p, elapsed)
                _assert_safe(self, out)

    def test_tick_preserves_forbidden_absence(self):
        """AC-S1-8: no FORBIDDEN key post-tick; any key tick adds is ambient."""
        minimal = {"schema_version": 1, "name": "Lar", "stage": "egg", "mood": "calm",
                   "bond": 0, "points": 0, "cosmetics": [], "milestones": 0, "sessions": 0}
        for elapsed in ELAPSED_SOUP:
            out = tick(minimal, elapsed)
            self.assertFalse(FORBIDDEN_KEYS & out.keys())
            added = set(out.keys()) - set(minimal.keys())
            self.assertLessEqual(added, {"session_warmth", "presence"}, elapsed)

    def test_presence_is_monotonic_under_sweep(self):
        """AC-S1-9: presence never decreases across interleaved transition+tick."""
        state = default_state()
        prev = state["presence"]
        for i, event in enumerate(EVENT_SOUP * 3):
            state = tick(state, ELAPSED_SOUP[i % len(ELAPSED_SOUP)])
            state = transition(state, event)
            self.assertGreaterEqual(state["presence"], prev)
            prev = state["presence"]

    def test_tick_then_transition_and_reverse_are_safe(self):
        """AC-S1-* : both tick∘transition and transition∘tick stay safe and keep
        every monotonic counter, over EVENT_SOUP x ELAPSED_SOUP."""
        state = default_state() | {"bond": 30}
        for event in EVENT_SOUP:
            for elapsed in ELAPSED_SOUP:
                a = transition(tick(state, elapsed), event)   # tick then react
                b = tick(transition(state, event), elapsed)   # react then tick
                for out in (a, b):
                    _assert_safe(self, out)
                    self.assertGreaterEqual(out["bond"], state["bond"])
                    self.assertGreaterEqual(out["milestones"], state["milestones"])
                    self.assertGreaterEqual(out["sessions"], state["sessions"])
                    self.assertGreaterEqual(
                        stage_index(out["stage"]), stage_index(state["stage"])
                    )
                state = a  # advance the running sweep via one composition


def _event_types():
    return (
        [{"type": t} for t in E.ALL]
        + [{"type": "unknown"}, {}, "garbage", None, 42]
    )


class BlendedMoodScorerIsSafe(unittest.TestCase):
    """v1.5 S2: score_mood is always a real, never-harmful mood."""

    CTXS = [None, 0, 50, 80, 100, -5, 10 ** 9, "x", float("nan"), float("inf")]
    LAST_EVENTS = [None, E.WIN, E.FEED, E.PLAY, E.PET, E.SESSION_START]

    def _combos(self):
        for et in _event_types():
            for warmth in range(0, 11):
                for last_event in self.LAST_EVENTS:
                    for ctx in self.CTXS:
                        state = default_state() | {
                            "session_warmth": warmth, "last_event": last_event,
                        }
                        if isinstance(et, dict):
                            event = dict(et)
                            event["context_pct"] = ctx
                        else:
                            event = et
                        yield state, event

    def test_score_mood_output_always_in_moods(self):
        """AC-S2-1: over the full cross product, the mood is always in MOODS."""
        for state, event in self._combos():
            self.assertIn(score_mood(state, event), MOODS)

    def test_score_mood_never_harmful(self):
        """AC-S2-6: the scorer never emits a harmful mood."""
        for state, event in self._combos():
            self.assertNotIn(score_mood(state, event), HARMFUL_MOODS)


class NarrativeLogIsBoundedFlavor(unittest.TestCase):
    """v1.5 S3: the log is bounded, all-string, growth-neutral, flavor-only."""

    def test_log_is_bounded(self):
        """AC-S3-1: len(log) <= LOG_CAP across the full event sweep."""
        state = default_state()
        for event in EVENT_SOUP * 4:
            state = transition(state, event)
            self.assertLessEqual(len(state["log"]), LOG_CAP)

    def test_log_entries_are_strings(self):
        """AC-S3-2: every log entry is a str."""
        state = default_state()
        for event in EVENT_SOUP * 4:
            state = transition(state, event)
            for entry in state["log"]:
                self.assertIsInstance(entry, str)

    def test_log_never_affects_growth(self):
        """AC-S3-3: a log pre-filled to capacity carries zero growth weight."""
        plain = default_state()
        logged = default_state() | {"log": ["one", "two", "three", "four", "five"]}
        validate(logged)
        for event in ([{"type": t} for t in E.ALL] * 5):
            plain = transition(plain, event)
            logged = transition(logged, event)
            for field in ("bond", "points", "milestones", "sessions", "stage"):
                self.assertEqual(plain[field], logged[field], field)

    def test_log_is_flavor_only(self):
        """AC-S3-4: no log entry ever contains a guilt/regret word."""
        state = default_state()
        seen = set()
        for event in EVENT_SOUP * 4:
            state = transition(state, event)
            seen.update(state["log"])
        # Drive an evolution too, so the "grew a little" line is covered.
        grown = default_state()
        for _ in range(30):
            grown = transition(grown, {"type": E.WIN})
        seen.update(grown["log"])
        self.assertTrue(seen)  # the sweep really did produce flavor
        for entry in seen:
            low = entry.lower()
            for banned in BANNED_FLAVOR:
                self.assertNotIn(banned, low, f"{banned!r} leaked into {entry!r}")


class LongRunIsSafe(unittest.TestCase):
    """v1.5 S4: the revived long_run event keeps every invariant."""

    def test_long_run_is_safe(self):
        """AC-S4-4: long_run (with or without context_pct) stays monotonic/safe."""
        for base in (default_state(),
                     default_state() | {"stage": "adult", "bond": 60, "session_warmth": 10}):
            for event in ({"type": E.LONG_RUN},
                          {"type": E.LONG_RUN, "context_pct": 90},
                          {"type": E.LONG_RUN, "context_pct": "x"}):
                after = transition(base, event)
                _assert_safe(self, after)
                self.assertGreaterEqual(after["bond"], base["bond"])
                self.assertEqual(stage_index(after["stage"]), stage_index(after["stage"]))
                # long_run also survives a tick composition on both sides.
                _assert_safe(self, tick(after, MAX_ELAPSED_SECONDS))
                _assert_safe(self, transition(tick(base, MAX_ELAPSED_SECONDS), event))


if __name__ == "__main__":
    unittest.main()
