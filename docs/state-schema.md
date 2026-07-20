# `state.json` schema (v1)

The complete, durable state of a Lararium pet. **One pet per user**, stored at
`~/.claude/lararium/state.json` (see `harness-notes.md §C`). Implemented and
enforced in `src/lararium/model.py`; persisted atomically by `storage.py`.

User *preferences* (hard mute, quiet hours) are intentionally **not** part of
this file — they live in a sibling `~/.claude/lararium/config.json`; see
`docs/config.md`. The pet's state stays a pure creature record either way.

```jsonc
{
  "schema_version": 1,          // int — for future migrations
  "name": "Lar",                // str — the pet's name (a nod to the Lares)
  "stage": "egg",               // enum: egg | baby | child | teen | adult
  "mood": "calm",               // enum: see moods below
  "bond": 0,                    // int ≥ 0 — MONOTONIC, only ever grows
  "points": 0,                  // int ≥ 0 — cosmetic currency (spendable, floored at 0)
  "cosmetics": [],              // list[str] — owned decorative item ids
  "milestones": 0,              // int ≥ 0 — MONOTONIC — celebrated wins
  "sessions": 0,                // int ≥ 0 — MONOTONIC — sessions shared
  "last_event": null,           // str|null — most recent event type (for display)
  "first_seen": null,           // str|null — OPTIONAL, write-once ISO-8601 "together since" date
  "equipped": null,             // str|null — OPTIONAL, owned cosmetic id currently shown decoratively
  "session_warmth": 0,          // int 0..10 — OPTIONAL, ephemeral per-session warmth; resets at session start
  "presence": 0,                // int ≥ 0 — OPTIONAL, MONOTONIC lifetime soft-tick count (never resets)
  "last_observed_at": null,     // int|null — OPTIONAL, epoch stamped at an entrypoint; consumed only as scalar elapsed
  "log": [],                    // list[str] — OPTIONAL, bounded (≤5) flavor-only narrative buffer
  "adult_form": null,           // str|null — OPTIONAL, forward-only monotonic-deepening identity; crystallizes at bond≥50, deepens to bonded at bond≥80
  "scene": null                 // str|null — OPTIONAL, marker id of standing transition-scene; set at SessionStart/IDLE/long_run seams
}
```

## Field contracts

| Field | Type | Rule |
|---|---|---|
| `schema_version` | int | Present; drives migration. |
| `name` | str | Free-form. |
| `stage` | enum | `egg → baby → child → teen → adult`. **Forward only** — never regresses. |
| `mood` | enum | One of the moods below. **No harmful mood exists.** |
| `bond` | int ≥ 0 | **Monotonic.** No event decreases it. Drives stage growth. |
| `points` | int ≥ 0 | The **only** reducible field, and only via an explicit `spend`, floored at 0. |
| `cosmetics` | list | Decorative only — never affects stats or growth. |
| `milestones` | int ≥ 0 | **Monotonic.** Count of celebrated wins. |
| `sessions` | int ≥ 0 | **Monotonic.** Count of sessions shared. |
| `last_event` | str/null | The last event type; purely informational. |
| `first_seen` | str/null | **OPTIONAL** (not in `_REQUIRED`). ISO-8601 date, e.g. `"2026-01-15"`. **Write-once**: `transition.py` stamps it only on the very first `SESSION_START` seen (while still `null`) and never overwrites it again. Purely a narrative "together since" marker for `render.checkin()` — never a count, never in `statusline()`. |
| `equipped` | str/null | **OPTIONAL** (not in `_REQUIRED`, same backfill discipline as `first_seen`). The id of an owned cosmetic (see `src/lararium/cosmetics.py::CATALOG`) currently shown next to the pet. Set only by an `EQUIP` event, and only when the item is already present in `cosmetics` — it can never grant ownership. Purely decorative: it is never read by `growth.py` and never affects `bond`/`stage`/`milestones`/`sessions` (proven in `tests/test_invariants.py::test_cosmetics_never_affect_growth`). |
| `session_warmth` | int 0..10 | **OPTIONAL** (v1.5 "soft tick"). An **ephemeral** per-session accumulator grown only by the pure `tick(state, elapsed)`. It is re-initialised to `0` at each `SESSION_START` (a fresh-session init, **never a decay**): it is never surfaced as a number, never compared across sessions, and touches no counter. Cap enforced by `validate()` (`model._AMBIENT`). |
| `presence` | int ≥ 0 | **OPTIONAL** (v1.5). A **lifetime, strictly monotonic** count of accumulated soft-tick units — a sibling of `bond`. It only ever climbs (grown only by `tick`, capped at `PRESENCE_CAP`); a gap never resets or decrements it. There is no "streak to break". |
| `last_observed_at` | int/null | **OPTIONAL** (v1.5). A wall-clock epoch stamped **only at the entrypoints** (`hook.py`, `statusline.py`). The pure core reads it back solely as a scalar `elapsed = now − last_observed_at`; no clock lives in `tick`/`transition`. |
| `log` | list[str] | **OPTIONAL** (v1.5). A **bounded** (`LOG_CAP = 5`) rolling buffer of fixed, **flavor-only** phrases surfaced at `/lar.pet` (`render.checkin`). Never a counter, never a timestamp, never a "you were away / missed / should" ledger; never shown in the statusline; never affects `bond`/`points`/`milestones`/`sessions`/`stage` (proven in `tests/test_invariants.py::test_log_never_affects_growth`). |
| `adult_form` | str/null | **OPTIONAL** (v1.7). A **forward-only, monotonic-deepening** identity marker. Crystallizes once at adulthood (bond≥50) — `transition.py` stamps it on first adult event when `null`, lazily backfilling pre-v1.7 adults. May deepen exactly once to the rare `bonded` at bond≥80; never reverses. Purely decorative: read only by `render.creature_for()` for persona display; never read by `growth.py`; identity never affects `bond`/`stage`/`milestones`/`sessions`/`points` (proven in `tests/test_invariants.py::IdentityCrystallizes`). The pet's `stance` (derived from `adult_form`) is used only to flavor the optional `/lar.scene` vignette. |
| `scene` | str/null | **OPTIONAL** (v1.7). A **flavor-only transition-scene marker**, set only at existing seams (SessionStart → "arrival", IDLE → "farewell", LONG_RUN → "vigil"), never a counter or state-machine. Read only on demand by `/lar.scene` pull (a pure read, never saves); surfaced in statusline as a passive ` ✦?` glyph (suppressed under mute/quiet). The vignette body is keyed to the scene id and flavored by `composite.derive()["stance"]`/`affinity`, purely reflective. Never mutates state; never affects `bond`/`stage`/`mood`/`points` (proven in `tests/test_invariants.py::SceneIsSafe`). |

### Backfill-on-load (never resets an existing pet)

Because `first_seen` is optional, a pre-Phase-4 `state.json` that predates this
field (and therefore lacks the key entirely) still passes `validate()` — the
key is simply absent from `_REQUIRED`. `storage.load()` backfills it as `null`
after a successful load (`state.setdefault("first_seen", None)`), so callers
always see a consistent shape, and — critically — `bond`, `stage`, and every
other field the old file already carried are read back **unchanged**. The pet
is never reset to an egg just because a new optional field landed. The date is
then stamped for real, once, on the next `SESSION_START`. No `schema_version`
bump is needed: this is a purely additive, optional field.

`equipped` (s3, the cosmetic shop) follows the identical discipline: a
pre-s3 `state.json` lacks the key entirely, still validates (it is in
`model._OPTIONAL`, never `_REQUIRED`), and `storage.load()` backfills it as
`null` (`state.setdefault("equipped", None)`) without touching `bond`,
`stage`, or any other existing field.

The four v1.5 fields (`session_warmth`, `presence`, `last_observed_at`, `log`)
follow the **exact same** discipline — all four are in `model._OPTIONAL`, never
`_REQUIRED`, and are backfilled at their neutral defaults by `storage.load()`
(`0`, `0`, `null`, `[]`). A pre-v1.5 `state.json` therefore loads intact, with
`bond`/`stage` untouched; requiring any of them would reject every existing pet
and reset it to egg, which is exactly the harm this project bans. No
`schema_version` bump: the additions are purely additive optional fields.

### The pull-based "soft tick" (v1.5)

There is no background process and no `refreshInterval`-driven tick — that would
be the Clippy anti-pattern and a write on the read-only render path. Instead the
loop is **pull-based**: an entrypoint reads the wall clock, computes
`elapsed = now − last_observed_at`, and calls the pure `tick(state, elapsed)`,
which advances `session_warmth`/`presence` **additive-only and capped** (Nystrom
"fixed update, variable render"). `tick` is a *sibling* of `transition`, never
threaded into it: no clock, no randomness, no I/O, idempotent at `elapsed = 0`,
and a negative/`None`/`NaN`/huge `elapsed` clamps to `0` — it can never subtract
(that would be decay). **Tick + save happen only in `hook.py`**; the statusline
is READ-ONLY — it may *derive* a display warmth on the fly but never ticks and
never saves.

## Moods (the full vocabulary)

`calm` · `content` · `happy` · `curious` · `cozy` · `sleepy` · `cheering` ·
`reassuring`

Deliberately **absent**: any `sick`, `sad`, `hungry`, `neglected`, `angry`, or
`dying` state. The bleakest mood is `reassuring` — the companion steadying *you*,
never suffering itself.

## Growth thresholds (cumulative `bond`)

| Stage | egg | baby | child | teen | adult |
|---|----|----|----|----|----|
| `bond ≥` | 0 | 3 | 10 | 25 | 50 |

Forgiving and front-loaded: early reveals come quickly, later ones are savoured.
Growth is a gift of shared time; it can never be lost or reversed.

## The "no decay / no death" guarantee, in code

Enforced structurally, not just by intent, and proven in
`tests/test_invariants.py` (a 6,859-step sweep over every event — real, hostile,
and malformed):

1. **No harm field exists.** There is no `health` / `hp` / `alive` / `hunger`.
   `model.FORBIDDEN_KEYS` are rejected by `validate()`, so the concept cannot be
   reintroduced silently.
2. **Monotonic counters.** `bond`, `milestones`, `sessions` and `stage` never
   decrease under any event.
3. **No harmful mood.** `mood` is always drawn from the safe set above.
4. **Safe under garbage.** Unknown/malformed events are a no-op that settles mood
   to `calm`; they never raise (a companion must not break the user).
5. **Corruption-safe load.** A missing/corrupt/unsafe file yields a fresh default
   pet rather than an error; saves are atomic (temp + `os.replace`).
6. **Additive-only tick.** The v1.5 `tick(state, elapsed)` can only ever *add*
   ambient warmth: `session_warmth`/`presence` never decrease under any elapsed
   (hostile ones clamp to `0`), so time itself can never harm the pet. Proven in
   `tests/test_tick.py` and `tests/test_invariants.py::test_tick_never_decreases_ambient`.
