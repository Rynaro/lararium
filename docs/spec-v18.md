---
eidolon: RAMZA
kind: spec
version: 1.8.0
created_at: 2026-07-21
title: Lararium v1.8 — "aspiration + idle-life" (expression / keepsakes / ambient / goal-witness)
status: frozen-for-implementation
tier: full
mode: RAMZA standard (full tier; single-agent adversarial critic pass)
plan_state: .spectra/plans/v18-aspiration-idle.state.json
acceptance: .spectra/changes/v18-aspiration-idle/acceptance.md
forge_report: docs/forge-v18-challenge-tension.md
scout_report: docs/scout-report-v17-preplanning.md
confidence: 88 (AUTO_PROCEED)
author: RAMZA
---

# Lararium v1.8 — Aspiration + Idle-life

> **v1.8 in one line.** Give the companion *aspiration without obligation*: more
> to express (richer scenes, moods, forms), forward-only things to *discover*
> (keepsakes you can only ever gain), a small autonomous *idle life* that
> advances with elapsed time, and a self-set *intention* the pet may hold and
> celebrate — with the hard, tested guarantee that nothing here can ever become a
> number, a streak, a deadline, a "behind" state, or a push.

**Upstream envelope (HONOR, do not re-litigate):** this spec builds directly on
`docs/forge-v18-challenge-tension.md` (FORGE reasoning verdict, confidence 82).
Its DECIDED items and its **7 red lines** are hard constraints here. Challenge
enters v1.8 *only as aspiration* — ceiling-raising, player-owned, forward-only
(zero floor-adding, pet-owned, losable). "Time-breaking" is **Reading (b)**:
deepen the decay-free ambient/idle engine that already ships in `tick.py`.
Reading (a) urgency/deadlines is OUT, rejected. Delivery is fixed: **pull
(`/lar.*`) + the existing passive statusline glyph only** — no new
interrupting/pushing hook; the hook path stays output-silent, `async`, exit-0.

**User decisions (confirmed, resolve FORGE's three escalations):** (1)
time-breaking = Reading (b) ambient/idle; (2) scope = the **FULL** three-layer
build in FORGE's sequence — (a) widen expression, (b) a forward-only
unlock/discovery field, (c) deepen the ambient idle engine; (3) **include
`/lar.goal`**, the self-imposed-goal *witness*, guarded so non-completion is
never surfaced.

---

## Scope

- **In (four work units, ordered a → b → c → goal):**
  - **U-A — Expression widening (H4, zero new engine, zero new field):** more
    adult-form variety, richer transition-scene vignettes, fuller mood
    expression — all inside existing safe seams (`composite.adult_variant`,
    `render._SCENE_*`, `render._ADULT_VARIANTS`).
  - **U-B — Keepsakes (forward-only discovery):** one new `_OPTIONAL` field
    `keepsakes: list[str]`, an append-only, deduped, catalog-bounded set of
    discovered ids, keyed to *how you work* by a pure eligibility derivation over
    monotonic counters. Surfaced by a one-time reveal line + a read-only
    `/lar.keepsakes` pull. Parallels the `cosmetics`/shop discipline.
  - **U-C — Ambient idle-life:** one new `_OPTIONAL` field `ambient: str | None`,
    a marker of the pet's most-recent autonomous moment, set by `tick` only when
    a real elapsed gap credits ≥1 unit. Deepens the decay-free ambient engine;
    additive-only, capped (via the existing `presence` cap), gap-only-credits.
    Surfaced on the next `/lar.pet` check-in.
  - **U-D — Goal witness:** one new `_OPTIONAL` field `goal: str | None`, a
    player-authored intention the pet *holds* and *celebrates* but never scores,
    tracks, or nags. Set/shown/completed only via the explicit `/lar.goal` pull.
- **Out (rejected / deferred):** Reading (a) urgency/deadlines (rejected —
  soul-level P0 change, owner-only); the World vector (still deferred, no seam);
  OS notifications (still deferred by design); every REJECT-row mechanic (streaks,
  prestige/resets, visible numbers/meters). See **Non-goals**.
- **Untouched:** the pinned-comfort mood path (`score_mood` early-return,
  transition.py:160-161); v1.5 Relationship (`session_warmth`/`presence`/`log`/
  `first_seen`); v1.7 Identity/Ritual persistence (`adult_form`/`scene`) — v1.8
  *reads and extends* them, never re-implements.
- **Three new fields only**, all `_OPTIONAL`, all dual-backfilled in
  `storage.load` AND `transition`, each with a dedicated `validate` branch:
  `keepsakes` (list-of-str, bounded), `ambient` (`str|None`), `goal` (`str|None`).
- **Statusline: zero new glyphs.** v1.8 adds no new standing marker to the
  critical status row (see the surfacing model / red line 2 rationale below).

---

## Explore audit trail (how this decomposition was chosen)

Three genuinely-distinct decompositions of the (already-decided) full build were
scored through `ramza-score --rubric explore`; the winner is the spine below.
Full gate records live in the plan-state `gates[]`.

| Candidate | Perspective | ramza-score | Verdict |
|---|---|---|---|
| **A** | Conservative — fewest new fields: discovery + ambient as pure *derivations* (no persistence), goal in `config.json` | **70.0** | solid |
| **B** | Pattern-parallel — **three** `_OPTIONAL` fields on shipped precedents (`cosmetics`/`scene`/`wish`), dual-backfill discipline | **81.0** | **solid (spine)** |
| C | Eventful — new coding events + a tiered discovery **state-machine** + goal routed through `transition` events | 49.0 | **weak — REJECTED** |

**Judge-merge (highest-scoring approach per dimension):**
- `[DECISION alignment→B]` Only persisted fields deliver FORGE's "watching
  accumulation" (keepsakes) and "semi-autonomy over lived time" (ambient); a pure
  derivation (A) loses the *the-pet-did-a-thing* felt continuity.
- `[DECISION correctness→B]` Each field maps 1:1 to a shipped, tested precedent:
  `keepsakes`↔`cosmetics` (append-only owned list + shop "affordable-only, never
  locked" render), `ambient`↔`scene` (`str|None` marker), `goal`↔`wish` (nullable
  invitation). The invariant discipline is a copy of proven code.
- `[DECISION simplicity→A (folded in)]` Adopt A's minimalism where it costs
  nothing: `goal` is an **inert passenger** the pure engine never reads
  (structurally uncoupleable from growth/mood, exactly A's config-isolation
  benefit, without leaving `state.json`); ambient reuses the *existing* `presence`
  cap rather than adding a counter.
- `[DECISION risk→A+B]` Additive-only `_OPTIONAL` fields + "never feed the scorer"
  = lowest blast radius; the pinned comfort early-return is untouched by
  construction.
- `[DECISION innovation→C, mechanisms rejected]` Keep only C's safe residue:
  discovery is a *reveal*, not a tiered ladder — no phase state, no "tier N of M".

**Why C was rejected (recorded anti-pattern):** a tiered discovery state-machine
reintroduces a *progress ladder* (a number and a "not-yet-tier-N" behind-state),
and routing `goal` through `transition` events couples a self-set intention to
the growth engine — both are the exact v1.5 `presence_streak` / v1.7 Candidate-C
failure class (a number + a behind-state), already rejected twice.

---

## Approach — aspiration, not obligation (the spine)

Every v1.8 surface sits on FORGE's **non-coercive pole**: it raises a *ceiling*
you reach toward (unlock / discover / deepen / hold an intention), never adds a
*floor* you can fall through (lose / expire / fall behind / neglect). This is not
new machinery — it is the reuse of **three shipped, tested safe patterns**:

1. **Forward-only field** (the `adult_form` crystallization + the `cosmetics`
   owned-list). Keepsakes are earned and never un-earned; the reveal is a
   surprise, absence is *silence* (never a greyed "locked" slot).
2. **Additive-only capped tick** (the `presence`/`session_warmth` soft-tick).
   Ambient life advances with elapsed time and can only ever *credit*; a gap
   "just pauses the clock" (`MAX_ELAPSED_SECONDS=3600`, unchanged).
3. **Pull + passive-glyph delivery** (the `/lar.*` verbs + the standing `☕?`/`✦?`
   markers). No new channel; the hook stays silent.

### The pure-sibling rule (pinned-comfort safety, red line 6)

Every new derived signal is a **pure read-only sibling** of the mood engine,
exactly as `composite.derive` is today. None of `keepsakes`, `ambient`, or `goal`
is ever read by `score_mood`; none is threaded before the pinned early-return
(transition.py:160-161). The two comfort moods stay pinned (a win always cheers,
a setback always reassures) *by construction* — `BlendedMoodScorerIsSafe` stays
green and gains no new inputs.

### GAP-1 surfacing model — how each new life reaches the user WITHOUT a push

The hook write-path is output-silent (`hook.sh` `>/dev/null`, `hook.py` returns 0
with no stdout). Ambient life and keepsake unlocks *advance* inside that silent
path (`tick`/`transition`), but are only ever *surfaced* on the next pull or
passive render — never pushed. **v1.8 adds zero new statusline glyphs and zero
hooks.**

| New life | Advances via (silent) | Surfaced via (pull / existing passive only) | Never |
|---|---|---|---|
| U-A new adult forms | `transition` crystallization (existing) | existing `creature_for` glyph (passive statusline) + `/lar.pet` | a push; a new glyph |
| U-A richer scenes | `transition` scene marker (existing) | existing `✦?` glyph + `/lar.scene` pull | a push; a new glyph |
| U-B keepsake unlock | `transition` union over monotonic eligibility | a one-time fixed "lately —" `log` line on the next `/lar.pet`; the full flavor via the read-only `/lar.keepsakes` pull | a new glyph; a count; an "unviewed" badge |
| U-C ambient moment | `tick` (only when a gap credits ≥1 unit) | a "while it was quiet —" line on the next `/lar.pet` check-in | a push; a new glyph; a count |
| U-D goal witness | the user's own `/lar.goal` pull only | `/lar.goal` (show), an optional present-tense witness line in `/lar.pet`, a growth-neutral celebration on `/lar.goal done` | a non-completion channel; a progress bar; a nag |

**Why no new statusline glyph for keepsakes/ambient (red line 2):** a permanent
"you have keepsakes" glyph is either always-on noise, or it turns off once viewed
— and "viewed vs unviewed" is precisely the behind-state that sank v1.7
Candidate-C. So keepsakes/ambient get **no glyph**: a fresh keepsake is announced
once via the inherently-recency `log`/"lately —" channel (not a tracker), and the
collection is browsed on demand. This keeps the "absent & silent, never behind"
discipline intact.

---

## Stories — map, dependencies, file sets

```
   U-A (expression: composite.adult_variant + render._SCENE_*/_ADULT_VARIANTS)
        │  (no new field, near-zero risk — ship FIRST, H4 core)
        ▼
   U-B (keepsakes)      U-C (ambient)      U-D (goal-witness)
   list[str] field      str|None field     str|None inert passenger
        └──────────────── shared spine ─────────────────┘
        model.py · transition.py · storage.py  (+ per-unit: tick / render / action)
```

**Dependency:** U-A is the near-disjoint first slice (touches `composite.py` +
`render.py` only). U-B / U-C / U-D each add one `_OPTIONAL` field via the **same
shared spine** (`model.py`, `transition.py`, `storage.py`) — same serialization
concern as v1.7's S2/S3: their edits are on disjoint line-regions of the same
functions (different `setdefault`, different `validate` branch, different
transition/tick block), so **sequence U-A → U-B → U-C → U-D**, or, if
parallelized under TRANCE, serialize the three spine files. `tick.py` (U-C only),
`action.py` (U-B/U-D branches, disjoint), the two new command `.md` files, and
`install.sh` (two heredoc additions) are single-owner and conflict-light.

---

## U-A — Expression widening (H4 core; no new field, no new mechanic)

**Felt purpose.** Most of the "dynamism" the user wants is *richer reflection and
surprise*, not new machinery: more personas to grow into, more warmth in the
scene vignettes, fuller mood expression. FORGE's H4 slice — ships first, near-zero
risk, all inside seams the invariant sweep already polices.

**Feature test:** fires during flow? **no** (pure derivations, surfaced on
pull/passive). · ignorable, zero penalty? **yes**. · reduces uncertainty or adds
a demand? **reduces** (more to notice, nothing to chase). **PASS.**

**Files / seams**
- `src/lararium/composite.py` — add 1–2 new adult personas to `adult_variant`
  (derived ONLY from `stage`/`bond`/`milestones`/`sessions`/`presence`, never
  cosmetics), each mapped to a `STANCES` label in `_VARIANT_STANCE`. If a new
  persona wants its own stance, extend `STANCES` (a calm/positive word) and add
  matching scene lines (below). `bonded` stays the sole forward-*deepening*
  target (transition.py:320-324) — new personas are alternate *base*
  crystallizations, so monotonicity is unchanged.
- `src/lararium/render.py` — a matching non-empty glyph in `_ADULT_VARIANTS` for
  every persona `adult_variant` can return; richer per-scene lines in
  `_SCENE_STANCE_LINE` / `_SCENE_AFFINITY_LINE` (optionally a third
  `composite.derive`-`focus`/`curiosity`-keyed line in `scene()` — pure,
  fixed-phrase). Fuller mood *phrasing* is allowed via `composite`-derived
  flavor; **MOODS stays fixed** (no new/harmful mood — no `model.MOODS` churn).
- **No new field, no new event, no `score_mood` change.**

**Mandatory invariant coverage (must ADD / keep green):**
- `test_variant_stance_values_in_stances` (AC-A-1) — every `_VARIANT_STANCE`
  value ∈ `STANCES`.
- `test_every_adult_variant_has_a_glyph` (AC-A-2) — completeness gate mirroring
  the `_MOOD_ACCENT` discipline; a new persona with no glyph is a loud failure.
- `IdentityCrystallizes::test_new_variants_are_cosmetics_immune` (AC-A-3) — a
  decked vs plain adult crystallizes the *same* form (new personas read no
  cosmetics).
- `SceneIsSafe::test_scene_vocabulary_dicts_are_flavor_only` (AC-A-4) — the
  **existing** exhaustive dict sweep auto-covers every new scene line for
  banned-vocab; `test_scene_lines_cover_every_stance` (AC-A-5) — every stance has
  a scene line (expression completeness).
- Regression anchors (must stay green): `CompositeStateIsSafe::test_stance_always_in_set`,
  `IdentityCrystallizes::test_adult_form_never_regresses_or_resets_to_egg`,
  `CosmeticsNeverAffectGrowth::test_cosmetics_never_affect_growth`.

**Acceptance:** AC-A-1 … AC-A-5.

---

## U-B — Keepsakes (forward-only discovery field)

**Felt purpose.** The pet *discovers* small keepsakes across its history — a
surprise reveal keyed to *how you work*, that you can only ever gain. This is
E9's "visible unlocking": a growing, browsable little collection, never a "3 of
10" checklist, never a locked/greyed slot. The `cosmetics`/shop pattern by
another name — you see only what's yours; the rest is absent and silent.

**Feature test:** fires during flow? **no** (unlocked silently in `transition`,
surfaced on pull). · ignorable, zero penalty? **yes** (never "you missed a
keepsake"). · reduces uncertainty or adds a demand? **reduces** (a warm reveal
when it happens), never a demand. **PASS.**

**New field:** `keepsakes: list[str]` — `_OPTIONAL`, **append-only / deduped /
catalog-bounded**. Never `_REQUIRED` (a pre-v1.8 file must load unchanged). Same
discipline family as the `log` list and the `cosmetics` owned-list.

**Field / seam design**
- `src/lararium/model.py` — add `keepsakes` to `_OPTIONAL`, to `default_state` as
  `[]`, and a **dedicated `validate` branch** mirroring the `log` branch: a list
  of at most `KEEPSAKES_CAP` strings (`KEEPSAKES_CAP = len(catalog)`). Membership
  in the catalog is enforced by the append path + the sweep (AC-B-4), exactly as
  the `log` branch checks shape, not content.
- `src/lararium/composite.py` — the pure discovery home (sibling of
  `adult_variant`): a fixed `KEEPSAKES` catalog `{id: {glyph, blurb}}` and
  `eligible_keepsakes(state) -> frozenset[str]`. **Every gate is a threshold over
  a MONOTONIC counter** (`bond` / `milestones` / `sessions` / `presence`, or the
  forward-only `stage` / `adult_form`) — so `eligible_keepsakes` is itself
  monotonic, which is the *structural proof* that the transition union can only
  ever grow (forward-only by construction, no explicit "never remove" code path
  needed). Hostile-safe (`_coerce_int`), never raises.
- `src/lararium/transition.py` — (a) `new.setdefault("keepsakes", [])` in the
  backfill block (transition.py:251-255, beside `adult_form`/`scene`); (b) AFTER
  the `log` append (transition.py:326-333, well past the pinned early-return), a
  forward-only union:
  `newly = composite.eligible_keepsakes(new) - set(new["keepsakes"])`; if
  `newly`, append `sorted(newly)` (deterministic, deduped) and append **one**
  fixed reveal line to `log` (`_KEEPSAKE_LOG_LINE`, a module constant swept for
  banned vocab). Growth-neutral by position (like the `log` append).
- `src/lararium/storage.py` — `state.setdefault("keepsakes", [])` in the load
  backfill list (storage.py:66-67) — dual backfill required.
- `src/lararium/render.py` — `keepsakes(state) -> str`: a warm, read-only listing
  of ONLY the discovered ids' glyph+blurb (from `composite.KEEPSAKES`), mirroring
  `action.shop_listing`'s "affordable-only, never a price, never a locked/behind
  item" discipline (action.py:50-68). No count, no "N of M", no undiscovered id.
  An empty collection → a warm "nothing found just yet — these come around as you
  and Lar share more time" line (never "0 keepsakes").
- `src/lararium/action.py` — a `do("keepsakes")` **read** branch (the `scene`/
  `shop` pattern, action.py:112-113): `return render.keepsakes(load())`, **no
  save**.
- `.claude/commands/lar.keepsakes.md` — new command (mirror `lar.scene.md`); its
  `install.sh` heredoc + "installed commands" echo. `bin/action.sh` dispatch is
  already generic.

**GAP-1 surfacing:** unlock happens silently in the hook's `transition`; the
reveal reaches the user as (1) the one-time `_KEEPSAKE_LOG_LINE` on the next
`/lar.pet` "lately —" line, and (2) the browsable `/lar.keepsakes` pull. **No new
statusline glyph** (avoids an unviewed/behind badge).

**Mandatory invariant coverage (must ADD):** `class KeepsakesAreForwardOnly` —
- `test_keepsakes_never_shrink` (AC-B-3) — over the 6,859-step hostile soup,
  `set(prev) ⊆ set(new)` at every step (forward-only, red line 2).
- `test_keepsakes_all_known_ids` (AC-B-4) — every entry ∈ catalog.
- `test_keepsakes_bounded` (AC-B-5) / `test_keepsakes_deduped` (AC-B-6).
- `test_keepsakes_never_affect_growth` (AC-B-7) — a full-keepsakes pet grows
  identically (mirror `test_scene_never_affects_growth`).
- `test_keepsakes_listing_shows_no_number` (AC-B-8) — `assertFalse(any(ch.isdigit()
  …))` over `render.keepsakes`, the **exact** `test_shop.py::test_no_balance_shown`
  discipline (no-count, red line 1).
- `test_keepsakes_listing_hides_undiscovered` (AC-B-9) — a partial collection
  renders no undiscovered blurb (red line 2, the shop "absent & silent" rule).
- `test_keepsakes_listing_is_flavor_only` (AC-B-10) — banned-vocab sweep over the
  listing AND over `_KEEPSAKE_LOG_LINE` (red line 7).
- Backfill: `test_load_backfills_keepsakes` (AC-B-11) + `test_transition_backfills_keepsakes`
  (AC-B-12) — dual backfill, no reset-to-egg. Read-only verb:
  `test_keepsakes_verb_is_read_only` (AC-B-13, mirror `test_scene_verb_is_read_only`).

**Acceptance:** AC-B-1 … AC-B-13.

---

## U-C — Ambient idle-life (tick-driven field)

**Felt purpose.** The pet has a *small autonomous life* that advances with time:
while the hours pass it naps in a sunbeam, tidies its corner, watches the cursor
blink. This is the safe "time-breaking" — Reading (b), the idle-game texture the
research doctrine describes — additive, un-losable, and richer as the pet's
lifetime `presence` grows. A gap only ever *credits*; nothing decays.

**Feature test:** fires during flow? **no** (set silently by `tick` in the hook,
surfaced on pull). · ignorable, zero penalty? **yes**. · reduces uncertainty or
adds a demand? **reduces** (a warm "here's what it got up to"), never a demand.
**PASS.**

**New field:** `ambient: str | None` — `_OPTIONAL`, the id of the pet's most-recent
autonomous moment (or `None`). Same discipline as `scene`; not a counter, so a
`str|None` `validate` branch, no `_AMBIENT` entry.

**Field / seam design**
- `src/lararium/model.py` — add `ambient` to `_OPTIONAL`, to `default_state` as
  `None`, and a `str|None` `validate` branch (mirror the `scene` branch,
  model.py:194-197).
- `src/lararium/tick.py` — a fixed `AMBIENT_MOMENTS` tuple of moment ids, and, in
  `tick`, **only when `units > 0`** (a real credited gap): set
  `new["ambient"] = AMBIENT_MOMENTS[_pick(new["presence"], units)]` where `_pick`
  is a pure, deterministic index (e.g. `(presence_units + units) % len`). This
  keeps every existing `tick` guarantee: **idempotent at `elapsed==0`** (no
  ambient set → `tick(state,0) == state`), **hostile-elapsed clamps to 0 units**
  (→ no ambient), **additive-only** (`presence`/`session_warmth` still only
  climb; `ambient` is a marker refresh, never a decrement, never a count). The
  "deepening" is that `presence` shapes which moment surfaces — a richer idle life
  as lifetime presence accumulates.
- `src/lararium/storage.py` — `state.setdefault("ambient", None)` in the load
  backfill; `src/lararium/transition.py` — `new.setdefault("ambient", None)` in
  the backfill block (dual backfill; `transition` never *sets* `ambient`, it only
  backfills it — `tick` owns the write, exactly as `tick` owns `presence`).
- `src/lararium/render.py` — an `_AMBIENT_LINE` map (id → fixed present-tense
  phrase) and, in `checkin`, a "while it was quiet — Lar {phrase}" line when
  `ambient` is set and NOT `_quiet()`. Present-tense, **never** "while you were
  away / you missed / you should" (banned-vocab-swept). **Not** added to
  `statusline` (the status row stays terse; no new glyph).

**GAP-1 surfacing:** `tick` sets `ambient` inside the silent hook path; it reaches
the user only on the next `/lar.pet` check-in line. No push, no glyph.

**Mandatory invariant coverage (must ADD / extend):** `class AmbientLifeIsAdditive`
(+ extend `SoftTickIsDecayFree`) —
- `test_tick_idempotent_at_zero_sets_no_ambient` (AC-C-3) — `tick(state,0)`
  deep-equals input.
- extend `SoftTickIsDecayFree::test_tick_preserves_forbidden_absence` (AC-C-4) —
  tick's added-key set is now `⊆ {session_warmth, presence, ambient}`.
- `test_ambient_always_known_or_none` (AC-C-5) — `ambient ∈ AMBIENT_MOMENTS ∪
  {None}` over the elapsed soup.
- `test_hostile_elapsed_sets_no_ambient` (AC-C-6) — negative/NaN/inf/huge/non-numeric
  elapsed → `ambient is None` (gap-only-credits, red line 3).
- `test_ambient_never_affects_growth` (AC-C-7) — a pet with `ambient` set grows
  identically (transition never reads it).
- `test_ambient_line_is_flavor_only` (AC-C-9) — banned-vocab sweep over every
  `_AMBIENT_LINE` phrase (red line 7); `test_ambient_line_shows_no_number`
  (AC-C-10) — no digit in the check-in; `test_ambient_line_suppressed_when_quiet`
  (AC-C-11) — graceful retreat / mute-able (red line 4 / P1-6).
- Backfill: `test_load_backfills_ambient` (AC-C-12) +
  `test_transition_backfills_ambient` (AC-C-13). Regression:
  `SoftTickIsDecayFree::test_tick_never_decreases_ambient` (AC-C-8) stays green.

**Acceptance:** AC-C-1 … AC-C-13.

---

## U-D — Goal witness (self-imposed intention; held, never scored)

**Felt purpose.** The safest challenge is the one *you* set. The pet may **hold**
a self-set intention ("ship the parser refactor") and **celebrate** it with you —
but it is a *witness*, never a taskmaster: it never tracks progress, never scores,
never nags, and non-completion is *invisible*. This is FORGE's guarded ADAPT row,
included only because the user pulled it explicitly (decision 3).

**Feature test:** fires during flow? **no** (set/shown only on the explicit
`/lar.goal` pull). · ignorable, zero penalty? **yes** (a goal never touched again
simply sits, warm and silent — never "overdue"). · reduces uncertainty or adds a
demand? **reduces** ("the pet's holding this with me"), never a demand. **PASS.**

**New field:** `goal: str | None` — `_OPTIONAL`, a nullable free-text intention.
Crucially an **inert passenger**: `transition` only *backfills* it and the pure
engine (`transition`/`tick`/`score_mood`) never *reads* it — so `goal` is
structurally incapable of coupling to growth or mood (the strongest possible form
of red lines 5 + 6).

**Field / seam design**
- `src/lararium/model.py` — add `goal` to `_OPTIONAL`, to `default_state` as
  `None`, and a `str|None` `validate` branch (mirror `scene`).
- `src/lararium/transition.py` — `new.setdefault("goal", None)` in the backfill
  block. **No read, no write of the value** anywhere in the pure core.
- `src/lararium/storage.py` — `state.setdefault("goal", None)` in the load
  backfill (dual backfill).
- `src/lararium/action.py` — a `do("goal", arg)` branch that writes `state.json`
  directly (load → set/clear → `save`; `save` re-validates), never through
  `transition`:
  - `arg` empty/None → **show**: `return render.goal_witness(load())` (read-only,
    no save).
  - `arg == "done"` → **celebrate + clear**: load, set `goal=None`, save; return
    `render.goal_celebration(before)` — a warm, **growth-neutral** vignette (zero
    counter change: completing gains no bond/points/milestone, so *not*
    completing costs exactly nothing — the sharpest anti-obligation guard).
  - `arg == "clear"` → **set aside**: load, set `goal=None`, save; a neutral
    "set aside — nothing lost" line (never "abandoned/failed", the mute-message
    discipline).
  - else (free text) → **set/replace**: load, set `goal = arg.strip()[:GOAL_CAP]`
    (defensive length cap), save; return `render.goal_set_ack(state)`.
- `src/lararium/render.py` — `goal_witness` / `goal_set_ack` / `goal_celebration`:
  fixed, present-tense phrases framing the user's echoed goal text, plus a
  `GOAL_STATUS_BANNED` constant (`{"pending","overdue","incomplete","unfinished",
  "deadline","progress","percent"}`) used by the completion-status sweep. Optional
  one-line witness in `checkin` when a goal is held and not `_quiet()`
  ("keeping your intention in mind: {goal}") — present-tense, never
  "not done".
- `.claude/commands/lar.goal.md` — new command (`!`sh action.sh goal
  "$ARGUMENTS"``); its `install.sh` heredoc + echo.

**The hard guard (non-completion is invisible).** There is NO verb, glyph, render
path, elapsed-driven behavior, or statusline surface that ever shows a goal as
pending / overdue / incomplete / behind, a progress bar, a count, or a deadline.
A goal is only ever: **held** (present-tense witness), **celebrated** (explicit
`done`), or **set aside** (neutral `clear`). Enforced by
`test_goal_witness_never_shows_completion_status` + no-number + banned-vocab +
no-new-glyph.

**GAP-1 surfacing:** entirely user-pull (`/lar.goal`); the optional `/lar.pet`
witness line is also a pull. No hook, no push, no silent-advance at all — the
goal never changes except by an explicit user verb.

**Mandatory invariant coverage (must ADD):** `class GoalIsAWitnessNeverAScore` —
- `test_goal_never_affects_growth` (AC-D-3) — goal-set vs no-goal pets grow
  identically over the soup (red line 5).
- `test_goal_not_read_by_score_mood` (AC-D-4) — `score_mood` is identical with/
  without a goal (proves it never threads the scorer / pinned return, red line 6).
- `test_goal_inert_under_transition` (AC-D-5) — a set goal is unchanged by every
  hostile-soup event (only `do("goal")` mutates it).
- `test_goal_phrases_are_flavor_only` (AC-D-6) — banned-vocab over the fixed
  witness/celebration phrases; `test_goal_witness_shows_no_number` (AC-D-7);
  `test_goal_witness_never_shows_completion_status` (AC-D-8, the `GOAL_STATUS_BANNED`
  sweep — the load-bearing "non-completion is invisible" gate).
- Action: `test_goal_set_is_state_only` (AC-D-9), `test_goal_done_clears_growth_neutral`
  (AC-D-10), `test_goal_clear_is_not_framed_as_loss` (AC-D-11).
- Backfill: `test_load_backfills_goal` (AC-D-12) + `test_transition_backfills_goal`
  (AC-D-13).

**Acceptance:** AC-D-1 … AC-D-13.

---

## New-verb checklist coverage (per scout FINDING-004)

Two new **read/witness** verbs; neither is a state-mutating *coding* event, so
neither adds an `events.py` const or a mood/points/bond mapping.

- **`/lar.keepsakes`** — (1) not a coding event → no `events.py` const; (2)
  `action.do("keepsakes")` read branch (no save); (3)
  `.claude/commands/lar.keepsakes.md`; (4) `install.sh` heredoc + echo.
  `bin/action.sh` dispatch already generic.
- **`/lar.goal`** — (1) not a coding event → no `events.py` const, no growth
  mapping (a direct `state.json` write, the `mute`-style discipline but on
  `state.json` via `save`); (2) `action.do("goal", arg)` branch (show=read,
  set/done/clear=write); (3) `.claude/commands/lar.goal.md` (`"$ARGUMENTS"`
  passthrough, the `lar.buy.md` pattern); (4) `install.sh` heredoc + echo.

---

## NON-GOALS (explicit — echoing FORGE's REJECT rows so implementation cannot drift)

- **No streaks / "days in a row" / "sessions in a row".** No `keepsake_streak`,
  no goal streak, no ambient streak. A streak is a thing you *break* → loss
  aversion + a behind-state (the v1.5 `presence_streak` rejection, HC4).
- **No prestige / reset / new-game-plus.** Never discard `bond`, `keepsakes`,
  `adult_form`, or any accumulation; never reset to egg. Continuity is sacred.
- **No time-pressure / deadline / urgency (Reading a).** No countdown, no
  limited-time-or-lose keepsake, no missable "seasonal" form, no goal deadline,
  no "expires". Elapsed time only ever *adds* (`tick`, `MAX_ELAPSED_SECONDS`
  unchanged).
- **No visible number / score / count / meter / progress-bar / percentage**
  anywhere user-facing — no "N keepsakes", no "X of Y discovered", no goal
  progress %, no ambient-life tally. (Enforced by the `isdigit()` sweeps.)
- **No state worse than a prior state** — no locked / greyed / unviewed / expired
  / missed / incomplete / behind / "available-until". Undiscovered keepsakes are
  *absent and silent*; a held goal is never "pending".
- **No new blocking / interrupting / pushing channel** — no new hook, no OS
  notification, no hook stdout, no new statusline glyph. All new surfaces are
  pull + the *existing* passive glyphs. The hook stays `async` + exit-0 + silent.
- **No re-coupling the pet's well-being to user behavior** — `keepsakes` /
  `ambient` / `goal` are all growth-neutral; goal completion is counter-free; the
  pet thrives unconditionally.
- **No feeding `score_mood` / touching the pinned early-return** — all three new
  fields are pure read-only siblings; none is threaded before transition.py:160.
  `model.MOODS` gains no member (no new/harmful mood).
- **No tiered/leveled discovery, no "quest tracker", no goal to-do list** — the
  rejected Candidate-C machinery. Discovery is a *reveal*, not a ladder.

---

## Red-line traceability — each FORGE red line → the guard that enforces it

| # | Red line (FORGE §Red lines) | Enforcing design guard | Named gate(s) |
|---|---|---|---|
| 1 | No visible number/count/streak/meter/%/progress-bar | keepsakes render + goal witness contain no digit; ambient is a phrase not a tally; composite vocab is words-only | AC-B-8, AC-C-10, AC-D-7 (`isdigit()` sweeps); existing `test_shop.py::test_no_balance_shown` discipline |
| 2 | No state worse than a prior state (locked/expired/missed/behind/incomplete) | keepsakes forward-only + never-render-undiscovered (shop "absent & silent"); goal never "pending"; ambient never cleared as penalty; **no new statusline glyph** (no unviewed badge) | AC-B-3, AC-B-9, AC-D-8 |
| 3 | No time-gate where inaction before a deadline costs | `tick` stays additive-only/capped/**gap-only-credits**; ambient set only when `units>0`; hostile/huge elapsed → no ambient; no keepsake/goal deadline | AC-C-3, AC-C-6, AC-C-8 (+ `SoftTickIsDecayFree`) |
| 4 | No new blocking/interrupting/pushing channel | zero new hooks; hook stays exit-0/silent; all reveals on pull + existing passive glyph; OS notifications still deferred | AC-X-2 (`hook.bats::hook.sh exits 0 and is silent`); "zero new glyph" design invariant |
| 5 | No re-coupling pet well-being to user behavior | keepsakes/ambient/goal all growth-neutral; goal completion counter-free; no prestige/reset | AC-B-7, AC-C-7, AC-D-3 (`*_never_affects_growth`) |
| 6 | No feeding the scorer's pinned path; no reachable harmful mood | none of the 3 fields read by `score_mood`; all appended after the pinned early-return; MOODS unchanged | AC-D-4, AC-X-3 (`BlendedMoodScorerIsSafe` stays green) |
| 7 | Banned-vocab holds on every new user-facing surface | banned-vocab sweeps over keepsakes listing, `_KEEPSAKE_LOG_LINE`, ambient lines, goal phrases, new scene lines (auto-swept) | AC-A-4, AC-B-10, AC-C-9, AC-D-6 |

---

## Acceptance Criteria

48 EARS-linted criteria are frozen in
`.spectra/changes/v18-aspiration-idle/acceptance.md` (U-A: AC-A-1…5 · U-B:
AC-B-1…13 · U-C: AC-C-1…13 · U-D: AC-D-1…13 · cross-cutting: AC-X-1…4). Every
VERIFY is a unittest name, a bats test, or the 6,859-step sweep exit that runs
under `make check`. Each unit's mandatory invariant class
(`KeepsakesAreForwardOnly`, `AmbientLifeIsAdditive`, `GoalIsAWitnessNeverAScore`)
is named there. No unit is "done" until its VERIFY set is green.
`ramza-ears-lint`: 48/48 pass.

## Rejected Alternatives

- **Candidate A — Conservative, fewest fields (score 70).** Discovery and ambient
  as pure *derivations* (no persisted field); goal in `config.json`. *Rejected as
  the spine* because a pure-derived discovery cannot *accumulate* (the joy FORGE
  names is "watching accumulation"), and a pure-derived ambient loses "the pet
  *did* a small thing" continuity across renders. **Kept from A:** its
  minimalism — `goal` as an inert passenger the engine never reads (config-grade
  isolation without leaving `state.json`), and reusing the existing `presence`
  cap for U-C instead of a new counter.
- **Candidate C — Eventful state-machine (score 49, weak).** A tiered discovery
  ladder + new coding events + goal routed through `transition`. *Rejected* as a
  hard P0 violation: a tier ladder is a progress number + a "not-yet-tier-N"
  behind-state, and routing goal through the growth engine couples a self-set
  intention to bond/mood — the exact v1.5 `presence_streak` / v1.7 Candidate-C
  failure class. **Kept from C:** only the safe residue — discovery as a *reveal*.

## Risks

- **P0 pinned-comfort regression (P0, mitigated):** no new field is read by
  `score_mood`; the early-return at transition.py:160-161 is untouched by
  construction. Gate: `BlendedMoodScorerIsSafe` stays green (AC-X-3); the three
  `*_never_affects_growth` tests.
- **P0 discovery becomes a "behind" checklist (P0, mitigated):** the exact
  v1.7-Candidate-C failure. Mitigation: keepsakes render is found-only (shop
  discipline) with a no-digit + no-undiscovered sweep; **no new glyph** (no
  unviewed badge). Gate: AC-B-8, AC-B-9.
- **P0 goal curdles into an obligation (P0, mitigated):** the highest-risk ADAPT.
  Mitigation: goal is an inert passenger (never read by the engine) + completion
  is growth-neutral (not completing costs nothing) + a dedicated
  no-completion-status sweep. Gate: AC-D-3, AC-D-4, AC-D-8.
- **P0 tick loses decay-freedom / idempotency (P0, mitigated):** ambient is set
  only when `units>0`, so `tick(state,0)==state` holds and hostile elapsed sets
  nothing. Gate: AC-C-3, AC-C-4, AC-C-6; `SoftTickIsDecayFree` extended.
- **P1 banned-vocab leak in new text (P1, mitigated):** "while you were away"-style
  guilt phrasing is the trap; use present-tense "while it was quiet". Gate:
  AC-A-4, AC-B-10, AC-C-9, AC-D-6.
- **P1 pre-v1.8 reset-to-egg (P1, mitigated):** all three fields `_OPTIONAL`,
  dual-backfilled in `storage.load` AND `transition`. Gate: AC-B-11/12,
  AC-C-12/13, AC-D-12/13, AC-X-4.
- **P2 shared-spine merge conflict:** U-B/U-C/U-D all edit `model.py`/
  `transition.py`/`storage.py`. Mitigation: sequence U-A→U-B→U-C→U-D, or serialize
  the three spine edits (disjoint line-regions). `tick.py`/`action.py`/commands/
  `install.sh` are single-owner.

## Confidence

Computed via `ramza-score --rubric confidence`: **88.25 → AUTO_PROCEED**
(pattern_match 90 — each field maps 1:1 to a shipped, tested precedent
`cosmetics`/`scene`/`wish` + the proven `tick`; requirement_clarity 90 — FORGE +
the three user decisions fix scope; decomposition_stability 85 — U-A→U-D mirrors
the v1.7 S1→S3 shape; constraint_compliance 88 — every red line has a named
gate). Residual uncertainty is confined to the OPEN decisions below and to A3
(does aspiration-only *read* as challenge — unverifiable without playtest).

## Open questions (residual trade-offs — not silently picked)

- **OPEN-1 — keepsake reveal channel.** Default: a one-time `_KEEPSAKE_LOG_LINE`
  on the next `/lar.pet` "lately —" line + a browsable `/lar.keepsakes` pull.
  Alternative: browsable-only (no in-checkin reveal). **Recommend the default**
  (the reveal is the joy; the log line is inherently recency, not a tracker).
- **OPEN-2 — goal storage: `state.json` vs `config.json`.** The directive placed
  `goal` in `state.json` as an `_OPTIONAL` field (honored here). `config.json`
  would give marginally stronger isolation (the pure core cannot even import it),
  at the cost of the dual-backfill symmetry. **Recommend the directed
  `state.json`-as-inert-passenger** (equal safety in practice, since the engine
  never reads it); flag `config.json` if the owner wants belt-and-suspenders.
- **OPEN-3 — number of new adult personas / new `STANCES` member in U-A.** A
  taste/appetite call. **Recommend 1–2 new personas** mapping to existing or one
  new stance — enough to feel fresh, few enough to keep each reveal special.
- **OPEN-4 — goal `done` growth.** Default: strictly growth-neutral (a warm
  vignette, zero counter change) so non-completion is truly costless.
  Alternative: a tiny bond nudge on completion — **rejected in the default** (it
  makes non-completion a soft "missed growth", the obligation curdle). **Recommend
  strictly growth-neutral.**
- **OPEN-5 — ambient statusline nuance.** Default: ambient stays entirely out of
  the statusline (terse row; check-in only). Alternative: a subtle ambient-flavored
  feeling in the status line. **Recommend out** (keeps the row terse, avoids any
  glyph/behind-state risk).

---

## Handoff — for VIVI (implementer)

**Build order (strict, test-anchored):**
1. **U-A first** (H4 core) — `composite.adult_variant` personas + `render`
   scene/adult-form/mood expression. **Zero new field.** Land AC-A-1…5 green
   before touching the spine. This proves the "expression widens with zero engine"
   claim and de-risks the rest.
2. **U-B keepsakes** — the new `list[str]` field end-to-end (model → composite
   eligibility → transition union → storage backfill → render listing → action
   read-verb → command → install). Anchor on `KeepsakesAreForwardOnly` +
   backfill + the `isdigit()`/undiscovered/banned-vocab sweeps (AC-B-1…13).
3. **U-C ambient** — the `str|None` tick field. Anchor on `AmbientLifeIsAdditive`
   + the extended `SoftTickIsDecayFree` (AC-C-1…13). Keep `tick(state,0)==state`
   sacred.
4. **U-D goal** — the inert-passenger `str|None` field + the `/lar.goal` verb.
   Anchor on `GoalIsAWitnessNeverAScore`, especially
   `test_goal_witness_never_shows_completion_status` (the load-bearing
   "non-completion is invisible" gate) and `test_goal_never_affects_growth`
   (AC-D-1…13).

**Test-anchoring expectation (tests are the acceptance gate):** every new
user-facing surface ships its matching invariant class in the SAME change that
adds the surface — never after. Write the sweep first where practical (the
`*_never_affects_growth` and `isdigit()` gates are copy-adaptations of existing
green tests). A unit is not "done" until its full AC VERIFY set is green AND the
existing 6,859-step sweep, `BlendedMoodScorerIsSafe`, `SoftTickIsDecayFree`,
`CosmeticsNeverAffectGrowth`, and `IdentityCrystallizes` stay green (regression).

**Loop-native verify gate:** `make check` (i.e. `make test` — the full
`unittest discover` incl. `test_invariants.py` — plus `make test-sh` — the
`bats` glue incl. `hook.sh exits 0 and is silent`). Green `make check` is the
single mechanical gate; there is no "done" without it.

**Hard invariants Vivi must not cross (P0):** no new hook / no hook stdout / no
new statusline glyph; nothing new read by `score_mood`; no field promoted to
`_REQUIRED`; no `schema_version` bump; no `model.MOODS` addition; every new
surface digit-free, banned-vocab-clean, forward-only or inert, and mute-able.

## Preflight / gate summary

- RS `full` (score 6: files-est 19 → +2, public-api → +1, novel → +1, stakes high
  → +2). Complexity 10 → `human_loop` (parallel-spec not invoked; standard full).
- Explore: A 70 · **B 81 (spine)** · C 49 (rejected); judge-merge recorded above
  and in the plan-state `gates[]`.
- `ramza-ears-lint`: 48/48 pass. `ramza-lint`: structural pass (full-tier sections
  present).
- Full-tier critic recorded (author ≠ checker; single-agent adversarial red-team
  pass — see plan-state `critic`). NOTE: this was a single-Eidolon adversarial
  self-review, not an independent second Eidolon; the mechanical invariant sweep
  is the true, independent acceptance gate.
- Confidence 88.25 → **AUTO_PROCEED**. Scope declared + criteria frozen + emission
  verified. Every gate is in `.spectra/plans/v18-aspiration-idle.state.json`.
