# `config.json` schema (per-user preferences)

The user's Lararium **preferences** — hard mute and quiet hours — stored at
`~/.claude/lararium/config.json` (overridable via `LARARIUM_CONFIG`, useful for
tests). Implemented and enforced in `src/lararium/config.py`, persisted
atomically the same way as `state.json` (`storage.py`).

**Preferences are deliberately NOT part of `state.json`.** The pet's state file
is a pure creature record (bond, stage, mood, ...); preferences are the user's
choices about *display*, not facts about the pet. Muting or setting quiet hours
never changes anything in `state.json`, carries zero penalty, and is fully
reversible at any time.

```jsonc
{
  "muted": false,          // bool -- true = the pet line renders EMPTY (hard off-switch)
  "quiet_hours": null      // {"start": "HH:MM", "end": "HH:MM"} | null
}
```

## Field contracts

| Field | Type | Rule |
|---|---|---|
| `muted` | bool | Default `false`. `true` is a **true off-switch**: the statusline pet line renders as an empty string. Distinct from (and stronger than) `LARARIUM_QUIET`, which only ever hides the wish glyph. Flipped by `/lar.mute` and `/lar.unmute` (`src/lararium/action.py`). |
| `quiet_hours` | `{start, end}` \| `null` | Optional display-suppression window, local time, `"HH:MM"` strings. May wrap past midnight (`start > end`, e.g. `22:00`–`07:00`). When the injected current time falls inside the window, the pet line renders but **omits the wish glyph only** — same effect as `LARARIUM_QUIET`, never a full empty line (that is `muted`'s job alone). |

## Defensive load (never breaks the statusline)

`config.load()` mirrors `storage.load()`'s discipline exactly: a missing file,
unreadable file, corrupt JSON, or malformed shape (wrong types, missing
`start`/`end` keys, etc.) all fall back to the safe default —
`{"muted": false, "quiet_hours": null}` — fully visible, never muted. It never
raises (AC-S2-5).

## The clock boundary (AC-S2-6)

`config.py` does no clock reads at all. The **only** place Lararium reads the
real wall clock is the statusline entrypoint (`src/lararium/statusline.py`),
which resolves `datetime.datetime.now()` once and passes it into
`render.statusline(state, now=..., muted=..., quiet_hours=...)` as an explicit,
injectable argument. `render.py` itself never touches `os` for time and never
touches `state.json`'s counters because of a clock read — quiet-hours logic is
purely a display decision, proven by `tests/test_render.py::test_clock_read_is_display_only`.

## Retreat ladder

`nothing` < `LARARIUM_QUIET` (hides the wish glyph only) < `quiet_hours`
(time-scoped hide of the wish glyph only) < `muted` (the pet line renders
empty — a real off switch). Every rung is penalty-free and fully reversible;
none of them ever touch `state.json`.
