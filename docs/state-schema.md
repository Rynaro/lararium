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
  "equipped": null              // str|null — OPTIONAL, owned cosmetic id currently shown decoratively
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
