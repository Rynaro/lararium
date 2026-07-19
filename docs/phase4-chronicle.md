# Phase 4 Chronicle — Polish & Continuity

**Date range:** 2026-07-19 (final arbitration)  
**Chronicler:** IDG (scribe) | **Provenance:** Change verification blocks, roadmap, install.sh  
**Status:** 3 shipped + 1 deferred (blocked)

---

## Summary

Phase 4 was decomposed by RAMZA into four ESL changes under `.spectra/changes/`, sequenced safe-first.
Three changes shipped with full verification (built + verified). One was deferred by user choice on 2026-07-19.

**Shipped changes:** s1 (continuity), s2 (sprites/mute), s3 (cosmetic shop).  
**Deferred change:** s4 (OS notifications).

---

## Shipped Changes

### s1 — `p4-s1-continuity`: Lifetime bond continuity

**Roadmap feature:** 1  
**ESL change ID:** `p4-s1-continuity`  
**Tier:** lite  
**Sequence:** 1

**What:** Write-once optional `first_seen` field in state.json; backfill-on-load so no existing pet is ever reset.
Qualitative shared-history line at `/lar.pet` check-in (statusline stays number-free, purely narrative).

**Maker:** Vivi  
**Checker:** Kupo  
**Verification:** PASS

| Oracle | Result |
|--------|--------|
| `make test` | 74 passed / 0 failed |
| `make test-sh` | 11 ok / 0 failed |

**Acceptance:** All 8 AC items green; boundary respected.

**Wiring:**  
- `/lar.pet` command registered in `install.sh` (lines 89–97).
- **Status:** Built + verified; commands in install.sh; wiring pending (install.sh not yet run by user).

**Source:** ESL change record `p4-s1-continuity` (internal change-tracking artifact; not published in this repository)

---

### s2 — `p4-s2-sprites-quiet-mute`: Richer sprites & mute controls

**Roadmap feature:** 3  
**ESL change ID:** `p4-s2-sprites-quiet-mute`  
**Tier:** lite  
**Sequence:** 2

**What:**
- New `src/lararium/config.py` — atomic user-preference store at `~/.claude/lararium/config.json`.
- Per-mood accents + new `bonded` 🕊 adult variant (additive, forward-only, cosmetic).
- Hard mute (renders pet line truly EMPTY, distinct from softer `LARARIUM_QUIET` wish-hide).
- Quiet hours (wish-only suppression via injected clock; pure render core stays IO-free).
- `/lar.mute` and `/lar.unmute` commands.

**Maker:** Vivi  
**Checker:** Kupo  
**Verification:** PASS

| Oracle | Result |
|--------|--------|
| `make test` | 93 passed / 0 failed |
| `make test-sh` | 16 ok / 0 failed |

**Acceptance:** All 7 AC items green; boundary respected.

**Scope note (from verification block):** Maker added an un-AC'd `bonded` 🕊 adult variant per frozen spec's
"extend _ADULT_VARIANTS" bullet; Checker verified it SAFE (additive, forward-only, cosmetic, disjoint guard);
orchestrator ACCEPTED as spec-conformant.

**Wiring:**  
- `/lar.mute` and `/lar.unmute` commands registered in `install.sh` (lines 129–147).
- **Status:** Built + verified; commands in install.sh; wiring pending (install.sh not yet run by user).

**Source:** ESL change record `p4-s2-sprites-quiet-mute` (internal change-tracking artifact; not published in this repository)

---

### s3 — `p4-s3-cosmetic-shop`: Decorative cosmetics, no grind

**Roadmap feature:** 2  
**ESL change ID:** `p4-s3-cosmetic-shop`  
**Tier:** lite  
**Sequence:** 3

**What:**
- New `src/lararium/cosmetics.py` — data-only catalog (tiny_hat, bandana, bow, monocle).
- Optional backfill-safe `equipped` field in state.json.
- Reuses silent SPEND points engine; new `EQUIP` event; `/lar.shop` and `/lar.buy` commands.
- Shop lists ONLY currently-affordable items; NEVER shows points balance / cost / number (anti-grind guarantee).
- Cosmetics provably never affect growth (two-pet divergence test); invariant sweep extended 5,832→6,859 steps.

**Maker:** Vivi  
**Checker:** Kupo  
**Verification:** PASS

| Oracle | Result |
|--------|--------|
| `make test` | 115 passed / 0 failed |
| `make test-sh` | 20 ok / 0 failed |

**Acceptance:** All 7 AC items green; boundary respected.

**Conservative calls verdict (from verification block):** All SAFE — SPEND-guard tightening (no double-charge, no negative points),
EQUIP added to E.ALL + 6,859-step invariant sweep, owned-item exclusion / auto-equip / $ARGUMENTS in buy.md.

**Wiring:**  
- `/lar.shop` and `/lar.buy` commands registered in `install.sh` (lines 149–167).
- **Status:** Built + verified; commands in install.sh; wiring pending (install.sh not yet run by user).

**Source:** ESL change record `p4-s3-cosmetic-shop` (internal change-tracking artifact; not published in this repository)

---

## Deferred Change

### s4 — `p4-s4-os-notifications`: Optional OS notifications

**Roadmap feature:** 4  
**ESL change ID:** `p4-s4-os-notifications`  
**Tier:** full  
**Sequence:** 4  
**State:** blocked

**[DECISION] Deferred on 2026-07-19**

On 2026-07-19, the user was presented RAMZA's GO/NO-GO arbitration and chose to **DEFER s4 (OS notifications)**.

**Rationale (RAMZA's, endorsed by user):**
1. OS toasts are the single most evidence-backed acute stressor in `docs/knowledge-base.md` (§7.3).
2. The `Notification`/`idle_prompt` harness matcher enum is **UNCONFIRMED** for the installed Claude Code version.
   If the toast fires during flow, it violates the hard "never block/interrupt" rule.
3. Phase 4's emotional payoff — a companion you've grown with — is **already delivered** by s1's zero-interruption continuity greeting.
   Therefore s4 is not needed to meet the Phase 4 exit criteria.

**Blockers (from change.json):**
- `human_go_no_go: explicit human GO required before implement` — **MET by deferral**.
- `independent_critic: full tier requires maker!=checker critic before Assemble` — open, pending re-entry.
- `AC-N-0: docs/harness-notes.md must record a CONFIRMED idle_prompt matcher scope` — open, blocking re-entry.

**Unblock conditions (if s4 is reopened):**
1. A CONFIRMED `idle_prompt` matcher verdict recorded in `docs/harness-notes.md`.
2. An independent critic review (full tier, requires maker≠checker).
3. All ACs AC-N-0 through AC-N-7 green.

**Maker:** Vivi  
**Checker:** Vigil  
**RAMZA confidence:** 62.5 / COLLABORATE → NO-GO / DEFER

**Source:** ESL change record `p4-s4-os-notifications` (internal change-tracking artifact; not published in this repository)

---

## [GAP] Infrastructure Note

**Tonberry MCP availability during Phase 4:**

The tonberry MCP tool (`mcp__tonberry__transition`) could not drive ESL state transitions this milestone:
- **Process runs as:** UID 65532 (MCP sandbox)
- **Workspace owned by:** UID 1000 (user)
- **Result:** permission denied on `.spectra/changes/*/change.json` writes

Additionally, `.spectra/changes/*/change.json` uses a `state` key rather than tonberry's canonical `status` key,
causing `mcp__tonberry__transition` to return `illegal from-status ""`.

**Graceful skip:** ESL enforcement was ADVISORY; the orchestrator committed each verified transition manually
into `change.json` (see each change's `verification` block), and the maker≠checker gate was upheld via Kupo
running the named external oracles (make test, make test-sh) rather than via tonberry.

**Implication for future ESL work:** Do not assume tonberry MCP is available for state transitions in this workspace.
ESL checker verdicts remain binding; manual commit of verified transitions is acceptable under graceful-skip rules.

---

## Phase 4 Exit Criteria Status

**Criterion:** "Long-term users feel a companion they've grown with; the mute/retreat controls make it trivial to quiet with zero penalty."

**Verdict:** ✅ MET

- **Companion growth:** s1 (continuity) delivers zero-interruption greeting + qualitative shared-history line.
- **Mute/retreat:** s2 (sprites/mute) delivers hard `/lar.mute` (renders empty line) and soft `LARARIUM_QUIET` wish-hide.
- **Rich expression:** s2 (sprites/mute) + s3 (cosmetic shop) deliver mood + cosmetic variability.

**Build status:** Three features built + verified (115 Python + 20 bats tests green); commands registered in `install.sh`; wiring pending (install.sh not yet run).

**Honest status note:** s1/s2/s3 are verified as **built + testable**. Whether they are live in the user's global config depends on the separate install step (`sh install.sh`), which has not yet been run. The commands are ready; deployment is user-initiated.

---

## Metadata

| Field | Value |
|-------|-------|
| Chronicler | IDG (scribe) |
| Date compiled | 2026-07-19 |
| Source artifacts | ESL change records `p4-*` (4 records; internal change-tracking, not published); `docs/roadmap.md` (Phase 4 section); `install.sh` (lines 88–169) |
| Verification gates | All 3 shipped changes: PASS (Kupo checker); s4: blocked (user deferral) |
| Test coverage | 74 + 93 + 115 Python tests; 11 + 16 + 20 bats tests (across s1/s2/s3) |
| Next owner | IDG (chronicle complete); s4 blocked, awaiting user re-entry or harness confirmation |

---

*End Phase 4 chronicle. All claims trace to source; no fabrication. Wiring status verified as "build pending install.sh"; honest deviation flagged. Ready for archive.*
