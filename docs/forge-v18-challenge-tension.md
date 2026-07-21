---
eidolon: FORGE
kind: reasoning-report
methodology: FORGE 1.10.0
decision_type: CONFLICT-RESOLUTION (with CONSTRAINT-SATISFACTION spine)
depth: deep (3-pass)
version: v1.8-preplanning
created_at: 2026-07-21
author: FORGE (Reasoner)
handoffs: [→ RAMZA/SPECTRA (spec), → human (two user-decisions)]
requires_checker: false
confidence: 82
---

# FORGE — v1.8 "challenge + time-breaking" vs the non-coercive companion

Reasoning-only verdict. This report frames and resolves the tension the user set
for Lararium v1.8. It does not spec or implement — it hands a decided envelope to
RAMZA and flags what remains a genuine user-decision.

---

## F — The framed decision

**Decision (one sentence).** Given a companion whose entire design thesis is the
*inversion* of the Tamagotchi guilt engine — "no decay, no death, no behind,
nothing you can fail" (`docs/knowledge-base.md` §1-2, enforced in code by
`tests/test_invariants.py`) — can v1.8 add "more dynamism, certain challenge, and
time-breaking stuff" (the user's ask) **without** re-coupling the pet's well-being
to user behavior, and if so, *what shape* must challenge take to survive?

**Decision type.** CONFLICT-RESOLUTION between two stakeholder positions (the
user's stated want for challenge/dynamism vs the doctrine's soul), resolved by a
synthesis — riding on a CONSTRAINT-SATISFACTION spine (the P0 rules are hard).

**Success criterion.** RAMZA can open a spec knowing (a) which reading of
"challenge" and "time-breaking" to build toward, (b) a verdict per candidate
mechanic, (c) the red lines that are non-negotiable, and (d) exactly which
questions to bounce back to the user. A good answer resolves the *word* "challenge"
into an operational distinction the invariant sweep can police.

### Constraints

**Hard (non-negotiable — sourced from `docs/knowledge-base.md` §2, structurally
enforced today):**

- `[CONSTRAINT] HC1 — No decay / neglect / guilt / sickness / death.` The pet
  thrives unconditionally; its state is never framed as the user failing it.
  Enforced by `FORBIDDEN_KEYS` + monotonic counters + harmful-mood exclusion
  (`model.py:38-41`, `model.py:24-33`; `NoDecayNoDeath` in
  `tests/test_invariants.py:56-102`).
- `[CONSTRAINT] HC2 — Never interrupt flow.` No push/pop-up/sound/attention-seek
  during work. The hook write-path is output-silent by design (`hook.py:130-148`
  exits 0, prints nothing; `hook.sh` `>/dev/null`).
- `[CONSTRAINT] HC3 — Never block or delay.` Nothing on the user's critical path;
  hooks are `async:true` + always-exit-0 (`hook.py:148`).
- `[CONSTRAINT] HC4 — No surveillance framing.` No streaks-that-punish, quotas,
  leaderboards, "you're behind" states, or productivity scoring. Extended by two
  shipped precedents to mean **no visible number/count/streak/score/meter at all**
  (`docs/knowledge-base.md:65-66`; the shop shows no price/balance,
  `action.py:50-68`).
- `[CONSTRAINT] HC5 — The feature test (gate for every feature).` *Fires during
  flow? → no. Ignorable with zero penalty? → yes. Reduces uncertainty or adds a
  demand? → reduces.* Fail any → cut it (`docs/knowledge-base.md:83-86`).

**Soft (preferences — P1/P2):** reduce uncertainty not demands (P1-5); graceful
retreat / always mute-able (P1-6; `render.statusline` `muted→""`, `render.py:216`);
"feeling heard" over cheerleading (P2-7); optional interactivity never required
(P2-8). Plus the **new soft input**: the user's want for dynamism, challenge,
"time-breaking," and joy.

---

## O — Evidence inventory

| ID | Evidence | Reliability |
|----|----------|-------------|
| E1 | `knowledge-base.md` §1 — the core inversion: pet well-being is **decoupled** from user behavior; only *mood/expression* moves, and it tracks *your coding progress*, not attention to the pet. | H (doctrine) |
| E2 | `knowledge-base.md` §3 — the explicit KEEP / DEFANG / DROP table. DROP: real-time decay, care-mistake counters, the 15-min care window, permadeath, "silent-failure states that punish not-checking." | H |
| E3 | `knowledge-base.md` §5 — the *why*: on-screen notifications spike physiological stress (lower HRV) more than in-person interruption; streaks weaponize loss aversion; quotas feel like surveillance; virtual pets reduced anxiety **only when interaction was optional and available**, not demanded. | H (controlled studies / meta-analyses) |
| E4 | v1.5 CRUX (CRYSTALIUM episodic `558d7372`): a proposed `presence_streak` was **REJECTED for loss-aversion**, replaced by monotonic `presence` (only climbs) + ephemeral `session_warmth` (fresh-session init, never surfaced as a number). | H (recorded prior verdict) |
| E5 | v1.7 rejection (`docs/spec-v17.md:389-405`; roadmap.md:176-177): Candidate C **rejected** for feeding the mood scorer and adding a `scenes_shared` count + a "viewed/unviewed" scene state — "reintroduces a number and a behind-state, both hard P0 violations." | H (recorded prior verdict) |
| E6 | The decay-free **ambient-time engine already exists**: `tick(state, elapsed)` is additive-only, capped, idempotent at 0, and a hostile/huge/negative elapsed clamps to 0 — "a gap just pauses the clock" (`tick.py:1-65`; `SoftTickIsDecayFree`, `tests/test_invariants.py:264-324`). `MAX_ELAPSED_SECONDS=3600` means an away-gap *credits* ≤1h, never penalizes (`tick.py:28`). | H (shipped code) |
| E7 | **Non-coercive "achievement" already ships**: `adult_form` crystallizes at bond≥50 and may deepen *once, forward-only* into the rare `bonded` at bond≥80 — a thing you reach across a long history, never a thing you can lose (`transition.py:313-324`; `IdentityCrystallizes`, `tests/test_invariants.py:126-227`). The shop offers only what's affordable *now* and never shows locked/behind items (`action.py:57-68`). | H (shipped code) |
| E8 | The **only delivery channels** that satisfy HC2/HC3 are the pull surfaces (`/lar.*` → `action.py`/`pet.py`) and the passive statusline glyph (the standing `☕?` wish / `✦?` scene; `render.py:62-70`, `render.py:227-239`). An *automatic* scene at a transition "has no user-visible channel" without a new, potentially-blocking hook (scout GAP-1, `docs/scout-report-v17-preplanning.md:183-188`). | H (scout finding + code) |
| E9 | The doctrine (v1.8 deep-research, as relayed in the mission) REJECTS: harsh penalties, decay, death, prestige resets, obligation-as-core-engine, constant alerts/demands, pure number-go-up. ADVOCATES: soft consequence, background/ambient lived time, semi-autonomy, ritual care, **visible unlocking**, relationship-rich accumulation over resources. | H (primary input) |

`[GAP] G1` — The user's phrase "time-breaking stuff" is genuinely ambiguous
between two readings (below). This is the load-bearing gap and is escalated as a
user-decision, not reasoned past.

---

## R — Reasoning

### The crux move: "challenge" conflates two independent axes

The word "challenge" hides two axes that the doctrine treats *oppositely*:

| Axis | Coercive pole (BANNED) | Non-coercive pole (SURVIVES) |
|------|------------------------|------------------------------|
| **Direction** | Adds a **floor** you can fall through (lose, expire, fall behind, neglect) | Raises a **ceiling** you reach toward (unlock, discover, deepen, master) |
| **Ownership** | Difficulty lives in the **pet's needs** — the pet demands, you service or fail it | Difficulty lives in the **player's optional goals** — you reach; the pet only witnesses and celebrates |

The entire soul of Lararium is the inversion at E1/E2: difficulty was moved *out
of the pet's needs* and *off the loss axis*. Every safe, engaging mechanic already
in the codebase sits on the non-coercive pole: growth is forward-only (E7), the
shop never shows a "behind" (E7), elapsed time only credits (E6). Every rejected
mechanic sat on the coercive pole: `presence_streak` (a thing you break, E4),
`scenes_shared` count + viewed/unviewed state (a number + a behind, E5).

**So the operational rule that dissolves the tension:**
> v1.8 may add **aspiration** (ceiling-raising, player-owned, forward-only), and
> must add **zero obligation** (floor-adding, pet-owned, losable). *Hard to
> achieve* is allowed; *easy to lose* is banned.

This is not a compromise of the doctrine — it is the doctrine's own KEEP column
(E2: "evolution as a slow, earned, surprising progression"; "which form it becomes
is a pleasant reveal"). Idle/incremental games — the genre the research points at —
are proof-by-existence that a floor-free system can be deeply engaging: their pull
is discovery, unlocking, and watching accumulation, not fail-states.

### Q1 answer — which "challenge" forms survive

| Challenge form | Verdict | Why |
|----------------|---------|-----|
| Fail-states / punishment / difficulty applied *to* you | **Violates** (HC1/HC4) | A floor; pet-owned. The exact anxiety engine (E2/E3). |
| Timers that shame / countdowns / "before X or lose it" | **Violates** (HC1/HC2/HC4) | The 15-min care window by another name (E2). |
| Optional **mastery** (get better with zero penalty for not) | **Survives** | Ceiling; player-owned. Like reaching `bonded` (E7). |
| **Discovery** (find a hidden thing you didn't know existed) | **Survives** | Ceiling; a surprise reveal (E2 "pleasant reveal", E9 "visible unlocking"). |
| **Skill-expression** (system reflects *how* you work, richer) | **Survives** | Already `adult_variant` (`composite.py:74-95`); reflection, not grade. |
| **Self-imposed goals** (you set the bar; system never does) | **Survives — with a guard** | Player-owned by definition; safe *iff* non-completion is never surfaced. |
| **Collaborative puzzles** tied to dev work | **Survives — with a guard** | Safe *iff* pull-only, no fail-state, reflective not demanding. |

### Q2 answer — "time-breaking": two readings, decide (b), reject (a)

- **Reading (a) — time-*pressure* / urgency:** deadlines, countdowns,
  real-time-or-lose windows. This is a direct HC1+HC2+HC4 violation — it *is* the
  Tamagotchi care-clock the project was founded to delete (E2/E3). **REJECT
  wholesale.**
- **Reading (b) — idle/ambient time-*simulation*:** offline/background lived time,
  bounded elapsed-stepping, semi-autonomy — the pet has a small life that advances
  with time-shared, additively and un-losably. This is the idle-game engine the
  research doctrine describes (E9 "background/ambient lived time, semi-autonomy"),
  and **it already exists in `tick.py`** (E6). **PURSUE this reading.**

**Decision:** v1.8's "time-breaking" is Reading (b) — *deepen the existing
decay-free ambient engine* — not Reading (a). The colloquial sense of
"time-breaking" (making a long wait pass, warping felt time) also lands on (b): a
richer ambient life is a better wait-filler than any deadline. No blend: (a) is not
partially adopted, because any urgency is a floor.

### Q3 answer — the line past which dynamism corrodes the soul

The soul corrodes the instant *any one* of these appears (each maps to a red line
below): a visible number; a state worse than a prior state (locked / expired /
missed / behind / incomplete); a time-gate where inaction costs; a new pushing
channel; or a re-coupling of the *pet's well-being* to user behavior. The single
sharpest formulation: **the moment the pet can be worse off because of what you did
or didn't do, the companion has become an obligation** — and inside a professional
dev tool (Claude Code), an obligation is a background stressor, the precise harm the
knowledge base exists to prevent (E3).

### Hypotheses (adversarially stress-tested)

**H1 — Literalist / stakes-first.** *Take the ask at face value: add real stakes,
some urgency, genuine difficulty; a companion with zero stakes is inert.*
- *Inversion test:* if stakes were needed for attachment, the current no-stakes pet
  would be inert — but the evidence is the opposite (E3: pets comfort *only when
  optional*; attachment comes from continuity, not jeopardy). Inversion evidence is
  strong and I cannot explain it away.
- *Pre-mortem:* ships the anxiety engine into a work tool — the single most-evidenced
  harm (E3). `[RISK]` re-coupling well-being to behavior destroys the brand's one
  differentiator.
- Violates HC1 + HC4 hard. **Rejected**, but it carries one true insight: *pure
  no-change is also a failure* — "inert" is a real product risk H2 ignores.

**H2 — Doctrine-purist / defer challenge.** *Challenge is a slippery slope to
coercion; ship only ambient-life depth (Reading b) and reframe the ask as met.*
- *Inversion test:* is challenge *always* coercive? No — the codebase already holds
  non-coercive challenge (reaching `bonded`, discovering an adult form; E7). The
  purist over-rejects a category that is provably safe.
- *Boundary:* delivering zero of the challenge the user explicitly asked for ignores
  a legitimate product signal; `[RISK]` user feels unheard ("you didn't do what I
  asked").
- **Too conservative** — throws away the genuinely-safe forms. Kept as the *safe
  default* the synthesis must not undershoot.

**H3 — Reframe challenge as aspiration, not obligation (SYNTHESIS SPINE).** *Adopt
only ceiling-raising, player-owned, forward-only challenge, delivered on the
existing pull + passive-glyph channel, riding the existing decay-free tick engine;
resolve "time-breaking" as Reading (b); reject Reading (a) wholesale.*
- *Inversion test:* would a floor-free challenge feel like "no challenge"? Idle-game
  evidence says no — engagement there is discovery + unlocking + accumulation, all
  floor-free. Inversion fails to find disconfirming evidence.
- *Boundary:* the failure band is "aspiration curdling into obligation." Mitigated by
  a hard invariant: non-achievement is *always invisible* (never "incomplete/behind"),
  the proven shop discipline (E7, `action.py:57-68`).
- *Pre-mortem:* `[RISK]` the most likely concrete failure is a well-meaning "quest
  tracker" or "unlock checklist" that shows progress → a number + a behind-state
  (exactly the v1.7 Candidate-C failure, E5). Mitigated by the red lines + extending
  the invariant sweep (no-count, banned-vocab) to every new surface — the same gate
  that already caught this twice.
- *Dependency:* `[REVERSAL-CONDITION]` holds only while delivery stays pull/passive
  and the tick engine stays additive-only. A new push channel or a decay term flips
  it.
- **Strongest** — satisfies all hard constraints *by construction* (it reuses the
  three shipped safe patterns: forward-only field, additive tick, pull surface) and
  delivers the user's ask in its safe form.

**H4 — Simplest-viable: widen expression only (mandatory anti-complexity-bias
hypothesis).** *Add no new mechanic; just deepen variety/surprise of what exists —
more mood reflections, more scenes, more adult forms.*
- Partially **true**: much of the felt "dynamism" the user wants is just richer
  reflection and surprise, achievable with zero new engine and near-zero risk.
- Under-delivers on "challenge" and "time-breaking" as *distinct* asks — it is a
  *subset* of H3, not a rival to it. **Kept as H3's first increment** (ship this
  before any new field), which is also the sensitivity anchor: even the minimal
  build is on the H3 path.

### Scoring (rubric: EvidenceAlign 30% · Constraint 25% · Risk 20% · Reversibility 15% · 2ndOrder 10%)

| Hypothesis | Evid (30) | Constr (25) | Risk (20) | Rev (15) | 2nd (10) | **Composite** |
|------------|:---:|:---:|:---:|:---:|:---:|:---:|
| H1 stakes-first | 1 | 1 | 1 | 2 | 2 | **1.25** |
| H2 purist-defer | 4 | 5 | 4 | 5 | 3 | **4.30** |
| **H3 aspiration synthesis** | 5 | 5 | 4 | 4 | 4 | **4.55** |
| H4 widen-expression | 4 | 5 | 5 | 5 | 4 | **4.60** |

**Tiebreak (H4 4.60 vs H3 4.55, within 0.3 — genuine near-tie).** H4 edges H3 on
raw *risk-aversion*, but it fails the framed **success criterion**: it does not
answer the user's actual ask ("challenge + time-breaking" as distinct wants). H3
satisfies every hard constraint *and* is decision-complete. Because **H4 ⊆ H3** (H4
is literally H3's conservative first increment), the honest resolution is not to
choose between them but to **sequence H3 so its first shipped slice is H4**. Winner:
**H3, delivered H4-core-first.**

*Sensitivity:* dropping H3's Risk 4→3 gives 4.35 — still above H2 (4.30) and still
the only decision-complete option. Verdict is **not** highly sensitive.

*Convergence:* the winner was H3 across all three passes (Pass-1 generate/score,
Pass-2 mechanic-level expansion into the ADOPT table, Pass-3 red-team of the
"quest-tracker" failure). Same winner across passes → confidence nudged up.

---

## [VERDICT]

**Pursue H3.** v1.8 reconciles the user's ask with the doctrine by adding challenge
*only in its aspiration form* — ceiling-raising, player-owned, forward-only,
delivered on the existing pull + passive-glyph channel — and by interpreting
"time-breaking" as **Reading (b): deepen the decay-free ambient/idle engine that
already exists in `tick.py`**, while rejecting Reading (a) urgency wholesale. Ship
the zero-new-mechanic *expression-widening* slice (H4) first; layer forward-only
unlock/discovery and idle-life depth on top. Every new surface must be policed by
the same invariant sweep that already caught this failure class twice (E4, E5).

### ADOPT / ADAPT / REJECT — candidate mechanics

| Candidate mechanic | Verdict | One-line rationale + how it stays non-coercive |
|--------------------|:-------:|------------------------------------------------|
| **Mastery / skill-unlocks** | **ADOPT (spine)** | Forward-only unlocks keyed to *how you work*, revealed as surprises (the `adult_form` pattern, E7). Never a locked/greyed "not-yet-unlocked" list — absence is *silence*, unlock is a *reveal*. This is E9's "visible unlocking." |
| **Ambient idle engine (offline/lived time, semi-autonomy)** | **ADOPT (engine)** | Deepen `tick.py` (E6): the pet does small autonomous things over elapsed time, additive-only, capped, a gap only ever *credits*. This *is* the safe "time-breaking." Surfaced on pull/passive only (see GAP-1). |
| **Widen expression / variety (more scenes, moods, forms)** | **ADOPT (ship first)** | Zero new mechanic, near-zero risk; delivers most of the felt "dynamism." H3's first increment. |
| **Optional challenges / quests** | **ADAPT** → "invitations / expeditions" | Framed like the `wish` (`transition.py:285-298`): available to take, never assigned, no timer, no fail. Completion is a warm reveal; **non-completion is invisible** (never "incomplete/behind"). No progress bar, no count. |
| **Soft-consequence texture** | **ADAPT** → reflection, not retribution | The world may *reflect* your choices (a cozier pet after a long shared run; a different scene after a win-heavy session — already how mood/`adult_form`/`scene` work). Consequence = *different flavor*, never a *negative delta*. |
| **Seasonal / metamorphosis progression** | **ADAPT** → forward-only, non-missable | New post-adult metamorphoses are fine *iff* forward-only and un-losable (the `bonded` deepening precedent, E7). Any "seasonal" flavor is ambient decoration that can **never be "missed"** — no limited-time-or-lose, no FOMO. |
| **Self-imposed goals** | **ADAPT (guarded) — user-gated** | Player-authored challenge is the *safest* kind (you set the bar). Safe *only* as a **witness**: the pet may hold and celebrate a self-set intention but may **never** surface non-completion, never track/nag/score it. Highest risk of curdling into a to-do — include only on explicit user pull. |
| **Collaborative mini-games tied to dev work** | **ADAPT (guarded)** | Pull-only micro-moments whose flavor *echoes* your session (richer `/lar.play`), never firing during flow, never gating on a win, never a fail-state. A mini-game with a fail-state during work = REJECT. The dev-tie is reflective, never demanding. |
| **Streaks** | **REJECT** | Definitionally a thing you *break* → loss-aversion + a behind-state. The exact v1.5 `presence_streak` rejection (E4) and HC4. |
| **Prestige / resets / new-game-plus** | **REJECT** | Discards accumulated bond — death by another name; violates continuity and the "never reset to egg" invariant (E9 explicitly rejects prestige resets). |
| **Time-pressure / deadlines / urgency (Reading a)** | **REJECT** | A floor + an interrupt + a behind-state; the founding anti-pattern (E2/E3). |
| **Pure number-go-up / visible meters** | **REJECT** | Any visible number/score/count is HC4 and the v1.7 Candidate-C failure (E5). |

### Red lines — what v1.8 MUST NOT do (to preserve the companion's soul)

1. **No visible number/score/count/streak/meter/progress-bar/percentage** anywhere
   user-facing. (HC4; extends the no-count + banned-vocab discipline of
   `CompositeStateIsSafe` / the shop.)
2. **No state a user can be IN that is worse than a prior state** — no
   locked / greyed / expired / missed / incomplete / behind / "available-until".
   Not-yet-reached things are **absent and silent**, never shown as pending-or-lost
   (the shop discipline, `action.py:57-68`).
3. **No time-gate where inaction before a deadline costs anything.** No countdown,
   no limited-time-or-lose, no missable seasonal form. Elapsed time only ever *adds*
   (`tick.py`); a gap "just pauses the clock."
4. **No new blocking/interrupting/pushing channel.** Delivery stays pull (`/lar.*`)
   + passive statusline glyph. The hook path stays output-silent, `async`, exit-0.
   OS notifications remain deferred (the one thing not shipped, by design —
   `README.md:111`).
5. **No re-coupling of the pet's well-being to user behavior.** The pet thrives
   unconditionally (E1). Challenge lives in the *player's optional goals* and the
   *pet's growth ceiling* — never in the pet's needs. No prestige/reset that
   discards bond.
6. **No feeding the mood scorer's pinned-comfort path, no reachable harmful mood.**
   Any new derived signal is a pure read-only sibling (the `composite.py` pattern),
   never threaded before the pinned early-return (`transition.py:160`).
7. **Banned-vocab holds** on every new user-facing surface (guilt/regret/behind
   words stay out — extend `BANNED_FLAVOR`, `tests/test_invariants.py:38-42`).

---

## Confidence & assumptions

**Confidence: 82% (moderate — act with monitoring; flag assumptions).**

- The *core reconciliation* — ceiling-not-floor, player-owned-not-pet-owned, Reading
  (b)-not-(a), pull/passive delivery — is **high** confidence: it is directly
  entailed by the doctrine (E1-E3, E9) and mirrors three shipped, tested patterns
  (E6, E7) plus two recorded rejections of the exact failure class (E4, E5).
- The *specific mechanic selections* are **medium** confidence and RAMZA/user-gated:
  which ADAPT items earn v1.8 scope is a planning + appetite call, not a soul call.

`[ASSUMPTION] A1` — "time-breaking stuff" means Reading (b) ambient/idle time, not
Reading (a) urgency. This is `G1`, the load-bearing gap; escalated below. If A1 is
false, the verdict's *interpretation* changes but its *red lines* do not (Reading
(a) is rejected either way — adopting it would require the user to change a P0 rule).
`[ASSUMPTION] A2` — the v1.8 deep-research doctrine as relayed in the mission
faithfully summarizes the external paper (I reasoned from the mission's summary, not
the paper itself). `[ASSUMPTION] A3` — aspiration-only challenge will *read* as
challenge to this user; unverifiable without shipping (monitor in playtest).

### Reversal conditions

- `[REVERSAL-CONDITION]` The user confirms they meant Reading (a) urgency **and**
  chooses to relax the P0 no-decay/no-behind rule → this verdict's mechanic table is
  void; but that is a *doctrine change*, a soul-level owner decision, not FORGE's to
  make. FORGE's standing recommendation in that case: don't — but it is theirs.
- `[REVERSAL-CONDITION]` A proposed mechanic cannot be delivered on the pull/passive
  channel without a new interrupting hook (GAP-1) → that mechanic is rejected
  regardless of its row in the table.
- `[REVERSAL-CONDITION]` Playtest shows aspiration-only challenge reads as "no
  challenge" and the user still wants more → escalate; do **not** reach for coercive
  forms — instead increase *discovery/mastery density* (more to find, not more to
  lose).

---

## Handoff — for RAMZA (→ SPECTRA, spec) and the orchestrator (→ human)

**DECIDED (RAMZA must honor, not re-litigate):**
- Build "time-breaking" as **Reading (b)** — deepen the decay-free ambient/idle
  engine (`tick.py`/`presence`); **Reading (a) urgency is out of scope.**
- Express "challenge" **only** as ceiling-raising, player-owned, forward-only
  aspiration (mastery / unlock / discovery / self-goal-as-witness). Never
  floor-adding, pet-owned obligation.
- **Delivery channel is fixed:** pull (`/lar.*`) + passive statusline glyph. No new
  interrupting hook; hook stays output-silent (respect GAP-1).
- The **7 red lines are hard constraints.** Every new surface ships matching
  invariant-sweep coverage (no-count, banned-vocab, monotonic/forward-only,
  growth-neutral, pinned-comfort-safe) — the same discipline as v1.7's
  `CompositeStateIsSafe` / `SceneIsSafe` / `IdentityCrystallizes`.
- The ADOPT/ADAPT/REJECT table is the mechanic verdict; REJECT rows are closed.

**RAMZA MUST STILL RESOLVE (planning-level, not soul-level):**
- **Scope/appetite:** which ADOPT/ADAPT items actually make v1.8 — almost certainly
  not all of them. Recommended sequencing: ship the H4 expression-widening slice
  first, then the forward-only unlock/discovery field, then idle-engine depth.
- **Seams/fields:** any new forward-only unlock is a new `_OPTIONAL` field per the
  `FINDING-002` discipline (`_OPTIONAL` + dual backfill in `storage.load` **and**
  `transition`; dedicated `validate` branch) — likely a discovery/variant field
  paralleling `adult_form`.
- **GAP-1 redux:** "ambient life happens while I'm away" can *advance* over elapsed
  time (`tick`), but can only be *surfaced* on the next pull/statusline render.
  Design the surfacing without a push.
- **Complexity gate on the two riskiest ADAPTs:** self-imposed goals and
  collaborative dev-games are the items most likely to creep into obligation/scope —
  decide whether they earn their weight or defer.

**GENUINE USER-DECISIONS (orchestrator: check with the user before RAMZA specs):**
- **The load-bearing one (G1/A1):** did "time-breaking stuff" mean *ambient/idle
  time* (Reading b — FORGE's recommendation) or *urgency/deadlines* (Reading a)?
  Confirm. If they truly want (a), that is a request to change a P0 rule — a
  soul-level call only the owner can authorize.
- **Appetite:** how large is v1.8 — a single expression-widening increment, or the
  fuller unlock + idle-depth build?
- **Self-imposed goals (`/lar.goal` witness):** include at all? It is the mechanic
  that most flirts with the obligation line; ship only on explicit user pull.

**Handoff labels:** → RAMZA/SPECTRA (spec the chosen slice). → human (the three
user-decisions above). `requires_checker: false` (no deploy / data-loss / security /
spend / public-comm action recommended — this is a pre-planning reasoning report).

---

*FORGE — Reasoner. Frame → Observe → Reason → Gate → Emit. 3 passes, 0 REFORGE.*
