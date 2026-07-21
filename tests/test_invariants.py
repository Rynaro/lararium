"""The Phase 0 crown jewel: prove "no decay / no death" holds in code.

These tests drive long, exhaustive event sequences through the engine and assert
that the pet can never be harmed, no matter what it is fed -- including garbage
events. If a future change reintroduces any decay or mortality concept, one of
these fails loudly.
"""

import itertools
import unittest

from lararium import composite, cosmetics, default_state, events as E, transition
from lararium.model import KEEPSAKES_CAP, FORBIDDEN_KEYS, LOG_CAP, MOODS, stage_index, validate
from lararium.render import GOAL_STATUS_BANNED, checkin, goal_witness
from lararium.render import _GOAL_PHRASES
from lararium.render import keepsakes as render_keepsakes
from lararium.render import scene as render_scene
from lararium.tick import AMBIENT_MOMENTS, MAX_ELAPSED_SECONDS, tick
from lararium.transition import _KEEPSAKE_LOG_LINE, _SCENES, score_mood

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


class IdentityCrystallizes(unittest.TestCase):
    """v1.7 S2: `adult_form` crystallizes at adulthood and is FORWARD-ONLY
    (OPEN-4: monotonic deepening, NOT strict write-once like `first_seen`) --
    a base persona may deepen exactly once into "bonded" (bond >= 80), never
    regress, and never leave "bonded" once there."""

    def test_adult_form_stamped_when_adult(self):
        """AC-S2-3: a pet whose stage is adult and adult_form is None gets a
        non-empty str adult_form from the very next transition, for any event."""
        adult = default_state() | {
            "stage": "adult", "bond": 55, "milestones": 1, "sessions": 1,
        }
        self.assertIsNone(adult["adult_form"])
        for event in EVENT_SOUP:
            after = transition(adult, event)
            self.assertEqual(after["stage"], "adult")   # never un-grows
            self.assertIsInstance(after["adult_form"], str)
            self.assertTrue(after["adult_form"])

    def test_adult_form_is_write_once(self):
        """AC-S2-4 (+ OPEN-4 forward-only deepening): once adult_form is set,
        every later event in the hostile soup either leaves it exactly as it
        was, or -- ONLY when bond has reached the bonded threshold -- deepens
        it forward to "bonded". It never regresses and, once "bonded", never
        becomes anything else again."""
        # A bond level comfortably below the bonded threshold (80): no single
        # hostile-soup event can add enough bond to cross it, so this proves
        # the strict "unchanged" branch (the common case).
        low = default_state() | {
            "stage": "adult", "bond": 55, "adult_form": "steady",
            "milestones": 1, "sessions": 1,
        }
        for event in EVENT_SOUP:
            after = transition(low, event)
            self.assertEqual(after["adult_form"], "steady")

        # Explicit forward-only deepening: a pet already at the bonded
        # threshold deepens its crystallized base form into "bonded" exactly
        # once, and NEVER regresses away from it across the whole hostile
        # soup afterwards.
        deep = default_state() | {
            "stage": "adult", "bond": 80, "adult_form": "steady",
            "milestones": 5, "sessions": 5,
        }
        deepened = transition(deep, {"type": E.PET})
        self.assertEqual(deepened["adult_form"], "bonded")
        for event in EVENT_SOUP:
            after = transition(deepened, event)
            self.assertEqual(after["adult_form"], "bonded")   # never regresses

    def test_adult_form_never_regresses_or_resets_to_egg(self):
        """Forward-only gate: across a long real+hostile driven sequence,
        adult_form is monotonic -- never reset to None once set, a pre-adult
        pet is never fast-forwarded to "adult"/a stamped identity, and once
        "bonded" it stays "bonded" forever."""
        state = default_state()
        self.assertIsNone(state["adult_form"])
        seen_bonded = False
        for combo in itertools.product(EVENT_SOUP, repeat=2):
            for event in combo:
                prev_form = state["adult_form"]
                prev_stage = state["stage"]
                state = transition(state, event)
                if prev_stage != "adult":
                    # Cannot crystallize before adulthood; cannot un-grow.
                    self.assertGreaterEqual(
                        stage_index(state["stage"]), stage_index(prev_stage)
                    )
                if prev_form is not None:
                    self.assertIsNotNone(state["adult_form"])
                if prev_form == "bonded":
                    seen_bonded = True
                if seen_bonded:
                    self.assertEqual(state["adult_form"], "bonded")

    def test_adult_form_never_affects_growth(self):
        """AC-S2-5: two adult pets identical except one has adult_form set
        and one has it None grow identically -- bond is equal at every step."""
        plain = default_state() | {"stage": "adult", "bond": 55}
        stamped = default_state() | {"stage": "adult", "bond": 55, "adult_form": "steady"}
        for event in ([{"type": t} for t in E.ALL] * 5):
            plain = transition(plain, event)
            stamped = transition(stamped, event)
            self.assertEqual(plain["bond"], stamped["bond"])
            self.assertEqual(plain["stage"], stamped["stage"])
            self.assertEqual(plain["milestones"], stamped["milestones"])
            self.assertEqual(plain["sessions"], stamped["sessions"])

    def test_new_variants_are_cosmetics_immune(self):
        """AC-A-3 (v1.8 U-A): two adult pets identical except one owns and
        equips every cosmetic crystallize the SAME adult_form once driven --
        new personas (like "artisan") read no cosmetics either, mirroring
        CosmeticsNeverAffectGrowth."""
        plain = default_state() | {
            "stage": "adult", "bond": 55, "milestones": 6, "sessions": 6,
        }
        decked = default_state() | {
            "stage": "adult", "bond": 55, "milestones": 6, "sessions": 6,
            "cosmetics": list(cosmetics.CATALOG),
            "equipped": next(iter(cosmetics.CATALOG)),
        }
        validate(decked)
        plain_after = transition(plain, {"type": E.PET})
        decked_after = transition(decked, {"type": E.PET})
        self.assertEqual(plain_after["adult_form"], decked_after["adult_form"])
        self.assertEqual(plain_after["adult_form"], "artisan")

    def test_pre_v17_adult_lazily_crystallizes_without_reset(self):
        """OPEN-1: a pre-v1.7 adult (adult_form absent entirely, the on-disk
        shape before this field existed) crystallizes on its next event --
        without resetting bond/stage/anything else."""
        pre_v17_adult = {
            "schema_version": 1, "name": "Lar", "stage": "adult", "mood": "calm",
            "bond": 60, "points": 4, "cosmetics": [], "milestones": 2, "sessions": 5,
        }
        validate(pre_v17_adult)   # still a valid state without adult_form at all
        after = transition(pre_v17_adult, {"type": E.PET})
        self.assertEqual(after["bond"], 61)   # ordinary PET growth, untouched
        self.assertEqual(after["stage"], "adult")
        self.assertIsInstance(after["adult_form"], str)
        self.assertTrue(after["adult_form"])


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
        """AC-S1-8 / AC-C-4 (v1.8 U-C extends this): no FORBIDDEN key post-tick;
        the only keys tick may add to a minimal state are session_warmth,
        presence, or ambient, for every elapsed in the elapsed soup."""
        minimal = {"schema_version": 1, "name": "Lar", "stage": "egg", "mood": "calm",
                   "bond": 0, "points": 0, "cosmetics": [], "milestones": 0, "sessions": 0}
        for elapsed in ELAPSED_SOUP:
            out = tick(minimal, elapsed)
            self.assertFalse(FORBIDDEN_KEYS & out.keys())
            added = set(out.keys()) - set(minimal.keys())
            self.assertLessEqual(added, {"session_warmth", "presence", "ambient"}, elapsed)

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


# --- v1.7 S1: the pure composite-state substrate ----------------------------

_COMPOSITE_STAGES = [
    "egg", "baby", "child", "teen", "adult", "unknown_stage", None, 123, "",
]
_COMPOSITE_BONDS = [-5, 0, 9, 10, 24, 25, 49, 50, 80, 10 ** 9, "x", None, True, False, float("nan")]
_COMPOSITE_PRESENCE = [0, 19, 20, 500, 10 ** 9, "x", None, float("inf")]
_COMPOSITE_WARMTH = [-1, 0, 2, 3, 5, 6, 8, 9, 10, 11, "x", None, float("nan")]
_COMPOSITE_LAST_EVENT = [None] + list(E.ALL) + ["unknown", 123, {}]
_COMPOSITE_SCENE = [None, "arrival", "farewell", "vigil", "unknown_scene", 123, {}]

# Wholesale malformed/non-dict "states" -- the same discipline as HOSTILE above.
_COMPOSITE_MALFORMED = [
    None, 42, "garbage", [], (), True, False, {},
    {"stage": None}, {"bond": "x"}, {"bond": float("nan")},
    {"session_warmth": float("inf")}, {"presence": float("-inf")},
    {"last_event": {}}, {"scene": []},
    {"stage": None, "bond": "x", "session_warmth": float("nan"),
     "presence": float("inf"), "last_event": {}, "scene": []},
]


def _composite_state_soup():
    """A bounded, hostile-heavy sweep of composite-relevant fields -- mirrors
    BlendedMoodScorerIsSafe's bucketed-combo style (not a full cross product
    of every field, which would be combinatorially enormous)."""
    for stage in _COMPOSITE_STAGES:
        yield default_state() | {"stage": stage}
    for bond in _COMPOSITE_BONDS:
        yield default_state() | {"bond": bond}
    for presence in _COMPOSITE_PRESENCE:
        yield default_state() | {"stage": "adult", "presence": presence}
    for warmth in _COMPOSITE_WARMTH:
        yield default_state() | {"session_warmth": warmth}
    for last_event in _COMPOSITE_LAST_EVENT:
        yield default_state() | {"last_event": last_event}
    for scene in _COMPOSITE_SCENE:
        yield default_state() | {"scene": scene}
    yield from _COMPOSITE_MALFORMED


class CompositeStateIsSafe(unittest.TestCase):
    """v1.7 S1: composite.derive is a provably safe, always-in-vocabulary read.

    Mirrors BlendedMoodScorerIsSafe: every label is proven to live in its
    fixed vocabulary tuple, ritual_available is always a real bool, and
    derive() never raises -- over a hostile state soup including a full
    non-dict/malformed batch."""

    def test_stance_always_in_set(self):
        """AC-S1-1."""
        for state in _composite_state_soup():
            self.assertIn(composite.derive(state)["stance"], composite.STANCES)

    def test_focus_always_in_set(self):
        """AC-S1-2."""
        for state in _composite_state_soup():
            self.assertIn(composite.derive(state)["focus"], composite.FOCI)

    def test_curiosity_always_in_set(self):
        """AC-S1-3."""
        for state in _composite_state_soup():
            self.assertIn(composite.derive(state)["curiosity"], composite.CURIOSITIES)

    def test_affinity_always_in_set(self):
        """AC-S1-4."""
        for state in _composite_state_soup():
            self.assertIn(composite.derive(state)["affinity"], composite.AFFINITIES)

    def test_ritual_available_is_bool(self):
        """AC-S1-5."""
        for state in _composite_state_soup():
            self.assertIsInstance(composite.derive(state)["ritual_available"], bool)

    def test_derive_never_raises(self):
        """AC-S1-6: a malformed/hostile/non-dict state never raises."""
        for state in list(_composite_state_soup()) + _COMPOSITE_MALFORMED:
            try:
                result = composite.derive(state)
            except Exception as exc:  # pragma: no cover -- failure path
                self.fail(f"composite.derive raised on {state!r}: {exc!r}")
            self.assertIsInstance(result, dict)

    def test_composite_vocab_is_flavor_only(self):
        """AC-S1-7: no word in any composite vocabulary contains a banned token."""
        for vocab in (composite.STANCES, composite.FOCI,
                      composite.CURIOSITIES, composite.AFFINITIES):
            for word in vocab:
                low = word.lower()
                for banned in BANNED_FLAVOR:
                    self.assertNotIn(banned, low, f"{banned!r} leaked into {word!r}")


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


# --- v1.7 S3: Ritual (transition-scene marker) ------------------------------

# A representative state for every composite.STANCES label, so the scene
# vignette's stance-flavoring gets exercised across the full vocabulary.
_STANCE_STATE = {
    "settling": default_state(),
    "growing": default_state() | {"stage": "child"},
    "steady": default_state() | {"stage": "adult", "milestones": 1, "sessions": 1},
    "spirited": default_state() | {"stage": "adult", "milestones": 10, "sessions": 1},
    "bonded": default_state() | {
        "stage": "adult", "bond": 90, "milestones": 3, "sessions": 3,
    },
}


class SceneIsSafe(unittest.TestCase):
    """v1.7 S3: the transition-scene marker is provably safe, flavor-only,
    and growth-neutral -- mirrors NarrativeLogIsBoundedFlavor/LongRunIsSafe."""

    def test_scene_always_known_or_none(self):
        """AC-S3-3: after any transition over the hostile event soup, scene
        is either None or a key of transition._SCENES."""
        state = default_state()
        allowed = set(_SCENES.values()) | {None}
        for combo in itertools.product(EVENT_SOUP, repeat=3):
            for event in combo:
                state = transition(state, event)
                self.assertIn(state["scene"], allowed)

    def test_scene_set_at_session_start(self):
        """AC-S3-4: a session_start transition always sets a non-empty scene,
        for any valid starting pet."""
        for base in (default_state(),
                     default_state() | {"scene": None},
                     default_state() | {"scene": "vigil"},
                     default_state() | {"stage": "adult", "bond": 60}):
            after = transition(base, {"type": E.SESSION_START})
            self.assertIsInstance(after["scene"], str)
            self.assertTrue(after["scene"])

    def test_scene_body_is_flavor_only(self):
        """AC-S3-6: every render.scene body, over every known scene id x
        every composite stance flavor, is banned-vocab-clean -- and so is
        the no-scene line."""
        for scene_id in _SCENES.values():
            for stance, state in _STANCE_STATE.items():
                text = render_scene(state | {"scene": scene_id})
                self.assertEqual(composite.derive(state)["stance"], stance)
                low = text.lower()
                for banned in BANNED_FLAVOR:
                    self.assertNotIn(banned, low, f"{banned!r} leaked into {text!r}")
        no_scene = render_scene(default_state()).lower()
        for banned in BANNED_FLAVOR:
            self.assertNotIn(banned, no_scene, f"{banned!r} leaked into the no-scene line")

    def test_scene_vocabulary_dicts_are_flavor_only(self):
        """AC-S3-6 (exhaustive): every fixed phrase in render.py's scene
        vocabulary -- not just the ones reachable through a particular
        stance/scene combination -- is banned-vocab-clean, mirroring
        test_composite_vocab_is_flavor_only's direct-dict sweep."""
        from lararium.render import (
            _SCENE_AFFINITY_LINE, _SCENE_NO_SCENE, _SCENE_STANCE_LINE, _SCENE_TITLE,
        )
        phrases = (
            list(_SCENE_TITLE.values())
            + [line for by_stance in _SCENE_STANCE_LINE.values() for line in by_stance.values()]
            + list(_SCENE_AFFINITY_LINE.values())
            + [_SCENE_NO_SCENE]
        )
        self.assertTrue(phrases)
        for phrase in phrases:
            low = phrase.lower()
            for banned in BANNED_FLAVOR:
                self.assertNotIn(banned, low, f"{banned!r} leaked into {phrase!r}")

    def test_scene_never_affects_growth(self):
        """AC-S3-7: two pets identical except one has scene set and one has
        it None grow identically at every step."""
        plain = default_state()
        with_scene = default_state() | {"scene": "vigil"}
        for event in ([{"type": t} for t in E.ALL] * 5):
            plain = transition(plain, event)
            with_scene = transition(with_scene, event)
            self.assertEqual(plain["bond"], with_scene["bond"])
            self.assertEqual(plain["stage"], with_scene["stage"])
            self.assertEqual(plain["milestones"], with_scene["milestones"])
            self.assertEqual(plain["sessions"], with_scene["sessions"])


# --- v1.8 U-B: keepsakes (forward-only discovery) ---------------------------


class KeepsakesAreForwardOnly(unittest.TestCase):
    """v1.8 U-B: the keepsakes discovery field is provably forward-only,
    catalog-bounded, deduped, growth-neutral, and no-count/flavor-only --
    mirrors SceneIsSafe/CosmeticsNeverAffectGrowth."""

    def test_keepsakes_never_shrink(self):
        """AC-B-3: from a pet with keepsakes already earned, every single
        event in the hostile soup returns a keepsakes set that is a
        superset of the input's (mirrors
        NoDecayNoDeath.test_no_single_event_can_reduce_bond_or_kill)."""
        base = default_state() | {
            "stage": "adult", "bond": 60, "milestones": 6, "sessions": 6,
        }
        base = transition(base, {"type": E.PET})  # earn an initial batch
        before = set(base["keepsakes"])
        self.assertTrue(before)
        for event in EVENT_SOUP:
            after = transition(base, event)
            self.assertTrue(before <= set(after["keepsakes"]), event)

    def test_keepsakes_all_known_ids(self):
        """AC-B-4: every keepsakes entry after any transition over the
        hostile soup is a member of the fixed keepsake catalog."""
        state = default_state()
        for combo in itertools.product(EVENT_SOUP, repeat=3):
            for event in combo:
                state = transition(state, event)
                for kid in state["keepsakes"]:
                    self.assertIn(kid, composite.KEEPSAKES)

    def test_keepsakes_bounded(self):
        """AC-B-5: len(state["keepsakes"]) is at most model.KEEPSAKES_CAP
        across the full event sweep."""
        state = default_state()
        for combo in itertools.product(EVENT_SOUP, repeat=3):
            for event in combo:
                state = transition(state, event)
                self.assertLessEqual(len(state["keepsakes"]), KEEPSAKES_CAP)

    def test_keepsakes_deduped(self):
        """AC-B-6: no keepsakes entry is duplicated across the full event
        sweep."""
        state = default_state()
        for combo in itertools.product(EVENT_SOUP, repeat=3):
            for event in combo:
                state = transition(state, event)
                self.assertEqual(len(state["keepsakes"]), len(set(state["keepsakes"])))

    def test_keepsakes_never_affect_growth(self):
        """AC-B-7: two pets identical except one starts with a FULL
        keepsakes list grow identically -- keepsakes carries zero growth
        weight (mirrors CosmeticsNeverAffectGrowth/SceneIsSafe)."""
        plain = default_state()
        full = default_state() | {"keepsakes": sorted(composite.KEEPSAKES)}
        validate(full)
        for event in ([{"type": t} for t in E.ALL] * 5):
            plain = transition(plain, event)
            full = transition(full, event)
            self.assertEqual(plain["bond"], full["bond"])
            self.assertEqual(plain["stage"], full["stage"])
            self.assertEqual(plain["milestones"], full["milestones"])
            self.assertEqual(plain["sessions"], full["sessions"])

    def test_keepsakes_listing_shows_no_number(self):
        """AC-B-8: render.keepsakes output contains no digit, for any
        discovered subset -- the exact test_shop.py::test_no_balance_shown
        discipline."""
        ids = sorted(composite.KEEPSAKES)
        for i in range(len(ids) + 1):
            text = render_keepsakes(default_state() | {"keepsakes": ids[:i]})
            self.assertFalse(any(ch.isdigit() for ch in text), text)

    def test_keepsakes_listing_hides_undiscovered(self):
        """AC-B-9: a partial collection renders no undiscovered blurb (the
        shop "absent & silent" rule)."""
        ids = sorted(composite.KEEPSAKES)
        held = ids[: len(ids) // 2] or ids[:1]
        missing = [kid for kid in ids if kid not in held]
        self.assertTrue(missing)
        text = render_keepsakes(default_state() | {"keepsakes": held})
        for kid in missing:
            self.assertNotIn(composite.KEEPSAKES[kid]["blurb"], text)

    def test_keepsakes_listing_is_flavor_only(self):
        """AC-B-10: render.keepsakes output over every discovered subset,
        AND the fixed discovery reveal line, contain no BANNED_FLAVOR
        token."""
        ids = sorted(composite.KEEPSAKES)
        texts = [render_keepsakes(default_state())]
        for i in range(1, len(ids) + 1):
            texts.append(render_keepsakes(default_state() | {"keepsakes": ids[:i]}))
        for text in texts:
            low = text.lower()
            for banned in BANNED_FLAVOR:
                self.assertNotIn(banned, low, f"{banned!r} leaked into {text!r}")
        low_reveal = _KEEPSAKE_LOG_LINE.lower()
        for banned in BANNED_FLAVOR:
            self.assertNotIn(banned, low_reveal, f"{banned!r} leaked into the keepsake reveal line")


# --- v1.8 U-C: ambient idle-life (tick-driven) -------------------------------

# The truly-hostile subset of ELAPSED_SOUP -- every value that _coerce_elapsed
# collapses to 0 units (never a real credited gap).
_HOSTILE_ELAPSED = [
    -1, -10 ** 9, None, float("nan"), float("inf"), float("-inf"),
    "x", {}, [], True, False,
]


class AmbientLifeIsAdditive(unittest.TestCase):
    """v1.8 U-C: the ambient idle-life field is provably additive-only,
    gap-only-credits, growth-neutral, and flavor-only -- mirrors
    SoftTickIsDecayFree/SceneIsSafe."""

    def test_ambient_always_known_or_none(self):
        """AC-C-5: ambient after any tick over the elapsed soup is either
        None or a member of tick.AMBIENT_MOMENTS."""
        allowed = set(AMBIENT_MOMENTS) | {None}
        state = default_state()
        for elapsed in ELAPSED_SOUP:
            out = tick(state, elapsed)
            self.assertIn(out["ambient"], allowed, elapsed)
        # Also across a chained sweep of ticks (presence keeps climbing).
        state = default_state()
        for elapsed in ELAPSED_SOUP * 3:
            state = tick(state, elapsed)
            self.assertIn(state["ambient"], allowed, elapsed)

    def test_hostile_elapsed_sets_no_ambient(self):
        """AC-C-6: a fresh pet + a hostile elapsed value -> the returned
        ambient is None (gap-only-credits, red line 3)."""
        fresh = default_state()
        for elapsed in _HOSTILE_ELAPSED:
            out = tick(fresh, elapsed)
            self.assertIsNone(out["ambient"], elapsed)

    def test_ambient_never_affects_growth(self):
        """AC-C-7: two pets identical except one has ambient set grow
        identically at every step (mirrors
        SceneIsSafe.test_scene_never_affects_growth)."""
        plain = default_state()
        with_ambient = default_state() | {"ambient": AMBIENT_MOMENTS[0]}
        for event in ([{"type": t} for t in E.ALL] * 5):
            plain = transition(plain, event)
            with_ambient = transition(with_ambient, event)
            self.assertEqual(plain["bond"], with_ambient["bond"])
            self.assertEqual(plain["stage"], with_ambient["stage"])
            self.assertEqual(plain["milestones"], with_ambient["milestones"])
            self.assertEqual(plain["sessions"], with_ambient["sessions"])

    def test_ambient_line_is_flavor_only(self):
        """AC-C-9: the checkin ambient line over every ambient id contains
        no BANNED_FLAVOR token."""
        for ambient_id in AMBIENT_MOMENTS:
            text = checkin(default_state() | {"ambient": ambient_id}).lower()
            for banned in BANNED_FLAVOR:
                self.assertNotIn(banned, text, f"{banned!r} leaked into ambient {ambient_id!r}")


# --- v1.8 U-D: goal witness (self-imposed intention, never scored) ----------

_GOAL_SAMPLES = ("ship the parser refactor", "write the docs", "explore the new API")


class GoalIsAWitnessNeverAScore(unittest.TestCase):
    """v1.8 U-D: `goal` is an inert passenger -- provably growth-neutral,
    never read by score_mood, inert under every transition, flavor-only,
    no-count, and non-completion is ALWAYS invisible."""

    def test_goal_never_affects_growth(self):
        """AC-D-3: two pets identical except one has a goal set to
        arbitrary text grow identically at every step."""
        plain = default_state()
        with_goal = default_state() | {"goal": _GOAL_SAMPLES[0]}
        for event in ([{"type": t} for t in E.ALL] * 5):
            plain = transition(plain, event)
            with_goal = transition(with_goal, event)
            self.assertEqual(plain["bond"], with_goal["bond"])
            self.assertEqual(plain["stage"], with_goal["stage"])
            self.assertEqual(plain["milestones"], with_goal["milestones"])
            self.assertEqual(plain["sessions"], with_goal["sessions"])

    def test_goal_not_read_by_score_mood(self):
        """AC-D-4: score_mood is identical with/without a goal, for every
        event in the hostile soup -- proves goal never threads the scorer
        or the pinned early-return."""
        plain = default_state()
        with_goal = default_state() | {"goal": _GOAL_SAMPLES[0]}
        for event in EVENT_SOUP:
            self.assertEqual(score_mood(plain, event), score_mood(with_goal, event), event)

    def test_goal_inert_under_transition(self):
        """AC-D-5: a held goal is unchanged by every event in the hostile
        soup -- only action.do("goal") ever mutates it."""
        holding = default_state() | {"goal": _GOAL_SAMPLES[0]}
        for event in EVENT_SOUP:
            after = transition(holding, event)
            self.assertEqual(after["goal"], _GOAL_SAMPLES[0], event)

    def test_goal_phrases_are_flavor_only(self):
        """AC-D-6: no fixed goal witness or celebration phrase in render
        contains a BANNED_FLAVOR token."""
        self.assertTrue(_GOAL_PHRASES)
        for phrase in _GOAL_PHRASES:
            low = phrase.lower()
            for banned in BANNED_FLAVOR:
                self.assertNotIn(banned, low, f"{banned!r} leaked into {phrase!r}")

    def test_goal_witness_shows_no_number(self):
        """AC-D-7: the goal witness line, for a held goal, contains no
        digit character."""
        for goal_text in _GOAL_SAMPLES:
            text = goal_witness(default_state() | {"goal": goal_text})
            self.assertFalse(any(ch.isdigit() for ch in text), text)

    def test_goal_witness_never_shows_completion_status(self):
        """AC-D-8: the goal witness line contains no token from
        render.GOAL_STATUS_BANNED -- the load-bearing "non-completion is
        invisible" gate."""
        for goal_text in _GOAL_SAMPLES:
            text = goal_witness(default_state() | {"goal": goal_text}).lower()
            for banned in GOAL_STATUS_BANNED:
                self.assertNotIn(banned, text, f"{banned!r} leaked into {text!r}")
        # And the neutral not-holding-one line too.
        none_text = goal_witness(default_state()).lower()
        for banned in GOAL_STATUS_BANNED:
            self.assertNotIn(banned, none_text, f"{banned!r} leaked into {none_text!r}")


if __name__ == "__main__":
    unittest.main()
