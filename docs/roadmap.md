# Lararium — Roadmap (the clear path)

A phased path from nothing to a companion that is *always around, clearly
present, and never in the way*. Each phase is independently shippable and
governed by the same gate: **it must never block, delay, guilt, or interrupt the
user.** See `knowledge-base.md` for the reasoning behind every choice.

Sequencing principle: **prove the safe surface first (statusline), add reactions
second, add optional joys third, add polish last.** Nothing later depends on a
risky capability; anything ⚠️VERIFY is confirmed *before* it becomes load-bearing.

---

## Phase 0 — Verify & scaffold ✅ DONE
**Goal:** remove the honesty-gate unknowns and lay a testable foundation.
- [x] Verified §8 open questions against Claude Code **v2.1.215** → `docs/harness-notes.md`.
      (Honest correction: `refreshInterval`, `FileChanged`/`CwdChanged`/`PostCompact`
      all exist; `Stop` *can* block → prefer non-blockable hooks + `async:true`.)
- [x] State scope decided: **one persistent pet per user** at `~/.claude/lararium/state.json`.
- [x] `state.json` schema defined → `docs/state-schema.md`, implemented in `src/lararium/model.py`.
- [x] **Pure, unit-tested state engine** built (Python, stdlib) → `src/lararium/`
      (`model` · `events` · `growth` · `transition` · `storage`). "No decay / no
      death" is enforced *in code* (forbidden-key rejection, monotonic counters,
      forward-only stages) and proven by an invariant sweep (6,859 steps as of
      the s3 cosmetic shop, up from 5,832 — every real event, including the
      shop's `spend`/`equip`, plus hostile/malformed input).
- **Exit criteria — MET:** 27 tests green (`make test`); harness assumptions
  documented; no P0 assumption falsified.

## Phase 1 — The pet is *around* (MVP) — built, wiring pending consent
**Goal:** an always-visible, calm companion. This alone delivers the "always
around, needs are clear" desire safely.
- [x] `bin/statusline.sh` renders the pet + mood line from `state.json`
      (emoji, width-aware via `$COLUMNS`, degrades to a calm egg on any error).
      Renderer is pure Python (`src/lararium/render.py`), tested.
- [x] `/lar.pet` check-in → `bin/pet.sh` + `.claude/commands/lar.pet.md` (warm, no metrics).
- [x] Default mood = calm; no animation, no demand, no sound.
- [x] Safe, reversible installer (`install.sh`/`uninstall.sh`): **composes** with
      an existing statusline, backs up settings, idempotent. Verified in a
      sandboxed `HOME`.
- [x] **Wired into live `settings.json`** (compose, global) with user consent;
      settings backed up; existing statusline preserved and rendered above the pet.
- **Exit criteria — MET (live).** The pet shows up on its own line below the
  existing statusline, adds **zero** latency (off the critical path), and does
  nothing attention-seeking. A user who never interacts just sees a calm egg.

## Phase 2 — The pet *responds* (ambient reactions) ✅ DONE (live)
**Goal:** it shares the run — happy at wins, reassuring after failures. All via
**non-blockable** hooks + `async: true` + always-exit-0.
- [x] **`PostToolUse` (matcher `Bash`, async)** classifies test/build/lint
      results from `tool_output.exit_code`: pass → `win` (cheer), fail →
      `setback` (reassurance). Routine tools & unrelated failures → neutral (no
      write), which is a natural rate-limit against flicker.
- [x] **`SessionStart`** → curious greeting (only on `startup`/`resume`, not
      compact/clear); **`SessionEnd`** → settle to calm.
- [x] Reassuring-not-disappointed after failures (verified in the demo).
- [x] Atomic, corruption-safe writes (from Phase 0 `storage.py`).
- **Deviation (honest):** the roadmap said use `Stop`; verification showed `Stop`
  **can block**, so it was dropped in favour of the non-blockable `PostToolUse`
  (+`async`), which covers wins *and* setbacks via exit code.
- **Not done (honest):** "present/cozy during a long wait" — there is no
  non-blockable hook that fires *while* a tool runs (`PreToolUse` can block), so
  it isn't faked; deferred. Concurrency: rapid hooks do a read-modify-write on
  `state.json`; writes are atomic (no corruption), a rare lost `+1` is benign.
- **Exit criteria — MET.** Mood tracks the run, not attention to the pet; hooks
  are async + exit 0, off the critical path (zero added latency). Takes effect
  next session (settings load at session start).

## Phase 3 — Optional joys (all penalty-free) ✅ DONE (live)
**Goal:** small, invited moments of delight and relief — never obligations.
- [x] **`/lar.feed` `/lar.play`** (`bin/action.sh` → `lararium.action`): instant warm
      micro-moment; cosmetic points accrue *silently* (no score shown).
- [x] **Gentle invitation** — a soft `☕?` `wish`, set once per session, fulfilled
      (never demanded) by feed/play, **no timer / no decay / no repeat-nag**,
      ignorable forever with zero effect. **`LARARIUM_QUIET=1`** hides it entirely
      (graceful retreat).
- [x] **`/lar.breather`** — opt-in ~45s **physiological-sigh** guide (highest-evidence
      acute relief); the pet breathes along. Pure guidance, no dependency.
- [x] **Growth/evolution reveal** — stage advances on cumulative bond (forward
      only); a transient `✨` marks the moment; the **adult form is a pleasant
      surprise** shaped by *style* (🦅 win-heavy · 🦉 presence-heavy · 🐦 steady).
      **No failure/stunt path** — proven by the invariant sweep.
- **Exit criteria — MET.** Every joy is opt-in; skipping any of them forever
  changes nothing about the pet (it has no well-being to lose). 62 Python + 11
  bats tests green.

## Phase 4 — Polish & continuity (3 shipped + 1 deferred)
**Goal:** attachment across sessions, without loss aversion.
- [x] Persistent pet across sessions; lifetime bond continuity (no death, ever).
      **Built + verified**: `p4-s1-continuity` (Vivi/Kupo), 74 Python + 11 bats tests green.
      Optional write-once `first_seen` field, backfill-on-load, qualitative shared-history line at `/lar.pet`.
      Commands wired in `install.sh`; wiring pending (install.sh not yet run).
- [x] Cosmetic shop (purely decorative; no stats, no grind).
      **Built + verified**: `p4-s3-cosmetic-shop` (Vivi/Kupo), 115 Python + 20 bats tests green.
      New `src/lararium/cosmetics.py`; `/lar.shop` and `/lar.buy` commands; anti-grind guarantee (no price display).
      Commands wired in `install.sh`; wiring pending (install.sh not yet run).
- [x] Richer sprite/mood set; per-user quiet hours & a hard mute toggle.
      **Built + verified**: `p4-s2-sprites-quiet-mute` (Vivi/Kupo), 93 Python + 16 bats tests green.
      New `src/lararium/config.py`, atomic user-preference store, bonded 🕊 adult variant, hard mute (renders empty line),
      quiet hours (wish-only), `/lar.mute` and `/lar.unmute` commands.
      Commands wired in `install.sh`; wiring pending (install.sh not yet run).
- [ ] Optional, off-by-default gentle OS notifications (idle seams only).
      **DEFERRED — 2026-07-19**: RAMZA GO/NO-GO presented to user, deferred by user choice.
      Rationale: OS notifications are the highest acute-stress vector in knowledge-base.md; `Notification`/`idle_prompt` harness
      matcher is UNCONFIRMED for installed Claude Code version; failure would violate hard "never block/interrupt" rule.
      Phase 4 continuity goal already met by s1 (zero-interruption greeting). See `p4-s4-os-notifications` change.json `blocked` state.
- **Exit criteria:** long-term users feel a companion they've grown with; the
  mute/retreat controls make it trivial to quiet with zero penalty.
  **STATUS (as of 2026-07-19):** three features shipped (s1/s2/s3), built + verified, commands in install.sh, wiring pending.
  One feature deferred (s4, blocked). Phase 4 emotional goal met.

---

## v1.5 — the "soft tick" game loop ✅ DONE
**Goal:** give the companion an *internal sense of time without decay* — mood and
warmth that reflect the rhythm of a session, never pressure. Pull-based, not a
background process (`ESL change v15-game-loop`, tier full).
- [x] **S1 — pure `tick(state, elapsed)`** (`src/lararium/tick.py`): additive-only,
      capped, idempotent at `elapsed=0`, hostile-elapsed clamps to `0` (never
      subtracts). Two ambient fields (`session_warmth` ephemeral, `presence`
      lifetime-monotonic) + `last_observed_at`, all `_OPTIONAL` with a
      `validate()` cap/floor group; backfilled on load. **Tick + save live only
      in `hook.py`**; the statusline stays READ-ONLY (derives display warmth, never
      saves — no `refreshInterval` tick, no Clippy anti-pattern).
- [x] **S2 — blended `score_mood`** (`transition.py`): a weighted argmax over
      `MOODS` (event + warmth + context% + history) that activates the once-orphan
      `sleepy`, while **pinning** the comfort moods (a win always cheers, a setback
      always reassures). Output is always a real, never-harmful mood.
- [x] **S3 — bounded narrative `log`** (`LOG_CAP=5`): fixed, flavor-only phrases
      surfaced at `/lar.pet` (`render.checkin`), never in the statusline. Never a
      counter/timestamp/regret ledger; never touches any growth counter.
- [x] **S4 — richer low-risk hook signals**: `hook._extract` reads
      `context_window.used_percentage` → `context_pct` on every event and revives
      the dead `long_run` event from `cost.total_duration_ms ≥ 120000` — using only
      signals already on the wire, with **no new hook registration**.
- **Exit criteria — MET:** 27 new tests + the existing 6,859-step sweep green
  (`make test` + `make test-sh`); the pure core stays clock/random/I/O-free;
  no ambient field ever decreases with elapsed.
- **Deferred (named):** a "present during a live long wait" hook
  (`PostToolBatch`/`TaskCompleted`/`SubagentStop`); `prompt`/`agent` hooks; an
  `idle_prompt` cozy OS line (same OS-notification stress vector as p4-s4);
  per-adult-variant use of `presence` (nightowl tuning).

## v1.7 — Identity + Ritual ("felt purpose") ✅ DONE
**Goal:** give the companion a *who it is becoming* (persistent Identity) and a
*small shared moment at the turns of a session* (Ritual), joined by a pure
composite-state substrate that never feeds the mood scorer — all of it guilt-free
and incapable of showing a number, streak, or "behind" state (`ESL change v17-identity-ritual`, tier full).
- [x] **S1 — composite substrate** (`src/lararium/composite.py`): pure sibling of
      `transition.py`, reads existing state and returns read-only qualitative
      labels {stance, focus, curiosity, affinity, ritual_available} from fixed safe
      vocabularies. Defensive, never raises, never threaded into `score_mood`.
      Comopsite labels appear only on pull surfaces (`render.checkin` / new
      `render.scene`), never in statusline.
- [x] **S2 — persistent Identity** (`adult_form` write-once/deepening): new
      `_OPTIONAL` field crystallizes a base adult at bond≥50 (monotonic), may
      deepen exactly once to rare `bonded` at bond≥80 (never reverses). Lazy
      backfill for pre-v1.7 adults on their next event. Identity is decorative to
      growth; cosmetics-immune; never feeds `score_mood`.
- [x] **S3 — Ritual as scene marker** (`scene` passive glyph + pull): new
      `_OPTIONAL` field set at existing seams (SessionStart/IDLE/long_run), never
      a counter. Statusline shows ` ✦?` marker (mute/quiet suppressed); `/lar.scene`
      pull returns 2–6 line flavor vignette keyed to scene id and flavored by
      `stance`/`affinity` (pure reflection, never scorer coupling). Scene never
      affects growth or state.
- **Exit criteria — MET:** 30 EARS-linted acceptance criteria frozen; 54 new
  Python tests green + the existing 6,859-step sweep green (`make
  test` 208 tests, `make test-sh` 22 tests). Composite/Identity/Scene all
  provably decorative; no pinned-comfort regression; pre-v1.7 state loads
  unchanged.
- **Deferred (named):** the World vector (place/environment module) — no seam
  exists; deferred v1.8+. Scene clear-on-view (read-only default, lowest risk).
  Per-adult-variant use of `presence`.
- **Crux decision recorded:** `adult_form` is monotonic-deepening-capable (allow
  drift over time), not strict write-once. Rejected Candidate C (score 46.5) for
  coupling composite into `score_mood` and adding `scenes_shared` count
  (reintroduced P0 "number/behind" surveillance).

---

## Guardrails carried through every phase
- **The feature test** (from the knowledge base): *fires during flow? → no. ·
  ignorable with zero penalty? → yes. · reduces uncertainty or adds a demand? →
  reduces.* Fail any → cut it.
- **Never** use blocking hooks (`PreToolUse`, `UserPromptSubmit`, blocking
  `Stop`) for pet logic.
- **No** decay, streaks, quotas, scores, "behind" states, sickness, or death.
- If a capability turns out impossible or unsafe: **stop and report honestly** —
  don't ship a workaround that could nag or block.

## Definition of done (v1)
A developer on a long coding run has a small creature quietly present in their
statusline that gets happy when things go well, keeps calm company while they
wait, and is gently reassuring when things break — costs them nothing, demands
nothing, and can be ignored or muted entirely without guilt or consequence.
