# Lararium — Knowledge Base

> A *lararium* was the Roman household shrine for the Lares: small domestic gods
> who watched over the home's welfare. Not a temple you pilgrimage to — a quiet
> presence that lives where you live. Lararium is that, for Claude Code: a
> tamagotchi-like companion that shares your long coding runs, brings a little
> joy, and takes the edge off the wait.

This document is the grounded knowledge base assembled **before** any code. It
synthesizes three research streams (tamagotchi mechanics, Claude Code extension
surfaces, developer-anxiety evidence) into a design that is *sane*, *honest about
what the harness can actually do*, and bound by one non-negotiable rule:

> **Lararium must never block, delay, guilt, or interrupt the user.** It is a
> companion, not an obligation. If a desirable feature would violate this, we
> drop it and say so plainly.

---

## 1. The core inversion (the whole idea in one move)

A classic Tamagotchi runs on **decay → neglect → guilt → death**. That loop is
precisely what makes it emotionally powerful *and* what makes it a "pocket-sized
guilt trip" that schools banned. The developer-anxiety evidence is unambiguous
that this loop is the wrong medicine for someone already anxious during a long
run.

So Lararium **keeps the tamagotchi form and inverts its engine:**

| Tamagotchi engine | Lararium engine |
|---|---|
| Needs decay on a real-time clock | Nothing decays; there is no clock pressure |
| Neglect accrues "care mistakes" | Inattention has **zero** penalty |
| The pet sickens and **dies** | The pet **cannot** suffer, sicken, or die |
| It beeps and demands care on *its* schedule | It only ever reacts at natural seams, silently by default |
| Guilt drives behavior | Presence and small shared wins bring comfort |

The pet's well-being is **decoupled from user behavior**. What *does* change is
its **mood and expression** — and those move in response to *your coding
progress*, not your attention to the pet. It's happy when your tests pass, calm
company while you wait, gently reassuring after a failure. It is never a second
job.

This single inversion is what lets us satisfy both the "always around, needs are
clear" desire **and** the "never add anxiety / never block" rule at the same
time.

---

## 2. Design principles (the hard rules)

Ordered by priority. P0 rules are non-negotiable and derive directly from the
anxiety evidence (see §5).

**P0 — Do no harm**
1. **No decay, neglect, guilt, sickness, or death.** The pet thrives
   unconditionally. Its state is never framed as the user failing it.
2. **Never interrupt flow.** No pop-ups, no sound, no attention-seeking while the
   user is actively working. Ambient by default; act only at a *seam* (a wait, a
   turn boundary, an explicit invite). This is the single most evidence-backed
   rule — unsolicited notifications are the interruption modality shown to spike
   physiological stress.
3. **Never block or delay.** Nothing Lararium does may sit on the critical path
   of the user's work. No blocking hooks, no latency added to tools or prompts.
4. **No surveillance framing.** No streaks-that-punish, quotas, leaderboards,
   "you're behind" states, or productivity scoring.

**P1 — Earn its place**
5. **Reduce uncertainty, don't add demands.** Every behavior must pass: *"Does
   this reduce uncertainty or add a demand?"* — it must reduce. Surface progress,
   not obligations.
6. **Graceful retreat.** The user can always ignore, quiet, or dismiss it with
   zero penalty. (This is the lesson from Clippy's autopsy: timing, context, user
   control, graceful retreat.)

**P2 — Actually comfort**
7. **"Feeling heard" over cheerleading.** Gentle, context-aware acknowledgment —
   especially during setbacks — beats empty hype (which can worsen impostor
   feelings). Warm, brief, honest.
8. **Optional interactivity, never required.** The user *may* pet/feed/play if
   they want a micro-moment of joy; ignoring it costs nothing.

**The one-line test for any feature:**
> Would it fire during flow? (must be *no*) · Can the user ignore it with zero
> penalty? (must be *yes*) · Does it reduce uncertainty or add a demand? (must
> *reduce*). Fail any → cut it.

---

## 3. What we keep, defang, and drop (tamagotchi mapping)

**KEEP (the joy without the guilt):**
- A **living creature with visible state** — the always-around presence.
- **Evolution / life stages** (egg → baby → child → teen → adult) as a *slow,
  earned, surprising* progression — but driven by cumulative *positive*
  activity/time-with-you, never by "care quality" you can fail.
- **Personality & surprise** — which form it grows into is a pleasant reveal,
  never a punishment for mistakes.
- **A light cosmetic economy** — earn soft "points" from coding milestones, spend
  on purely cosmetic food/accessories. Optional, never grind-y.
- **Lineage / continuity** — instead of death, the companion persists and grows
  across sessions; long-term attachment without loss aversion.

**DEFANG (keep the shape, remove the sting):**
- **"Needs" (hunger/happiness)** → reframed as **mood/expression** that reflects
  *your* run, not depletion the user must service. A "need" is at most an
  *invitation* ("I'd love a snack ☕"), never a countdown.
- **Feeding/playing** → optional micro-joys with instant positive feedback, no
  obligation and no penalty for skipping.

**DROP entirely (the anxiety engine):**
- Real-time un-pausable decay · care-mistake counters · sickness/medicine loops ·
  the discipline/scold/punishment loop · audible nagging & the 15-min care window
  · permadeath and neglect-death · weight/junk-food guilt · silent-failure states
  that punish not-checking.

---

## 4. Claude Code capability map (honest feasibility)

Verdicts for each surface a companion could use. **Confidence is flagged** —
anything marked ⚠️VERIFY must be checked against the installed Claude Code
version before it becomes load-bearing.

| Surface | Verdict | Role in Lararium |
|---|---|---|
| **Statusline** (custom `command` script) | ✅ Solid | **PRIMARY** always-visible pet display |
| **State files** under `~/.claude/` | ✅ Solid | Durable JSON pet state, no DB needed |
| **Event hooks** (SessionStart, Stop, PostToolUse, Notification, SessionEnd, UserPromptSubmit, PreToolUse, SubagentStop, PreCompact) | ✅ Solid these exist | React to coding events; tick mood at seams |
| **Custom slash commands / skills** (`.claude/commands`) | ✅ Solid | Optional `/lar.feed` `/lar.play` `/lar.pet` interactions |
| **Notification hook → OS notify** | ✅ Real, 🟡 use sparingly | Gentle, opt-in nudges *only at idle seams* |
| **MCP server backend** | ✅ Possible, ⚠️ overkill | Only if state must sync to an external service |
| Statusline **timer refresh** (`refreshInterval`) | ✅ Verified real | *Not required* by our design (no decay) — leave unset |
| Hooks: **FileChanged / CwdChanged / PostCompact** | ✅ Verified real | All exist and are non-blockable (see harness-notes) |
| **Output styles** | ❌ Not useful | Don't theme companion UI |
| Background daemon / cron ticker | ❌ Avoid | Unnecessary complexity; and idle-ticking is an anti-pattern anyway |

**Load-bearing facts we're confident in:**
- The **statusline** is a `command`-type script configured in `settings.json`. It
  receives a JSON blob on stdin (session id, model, workspace/cwd, git repo,
  context-window %, cost/duration, version), renders one-or-more lines of
  emoji/Unicode/ANSI-colored text, and **re-renders on conversation events** (new
  assistant message, compaction, mode change), debounced. It is pure output —
  non-interactive, zero-latency, never blocks. This is the ideal "always around"
  surface.
- **Hooks fire on events, not continuously.** `PostToolUse`, `Notification`,
  `SessionStart`, and `SessionEnd` are **structurally non-blockable** — the safe
  surfaces for a companion. **Correction (verified):** `Stop` **can** block (via
  exit 2), as can `PreToolUse` / `UserPromptSubmit` / `PreCompact` — Lararium must
  **never** block on them (P0 rule 3). Belt-and-suspenders: our hook glue always
  exits 0 and is marked **`async: true`**, which guarantees a hook never sits on
  the user's critical path. Full verdicts in `harness-notes.md`.
- **State** lives in plain JSON under `~/.claude/` (user scope, all projects) or
  the project's `.claude/` — no database, atomic write-then-rename to stay safe.

**Honest consequence of "no decay":** because the pet doesn't deplete over time,
Lararium **does not need** a real-time idle ticker at all. That neatly sidesteps
the one load-bearing uncertainty (does the statusline refresh on a timer while
idle?) — we simply don't rely on it. The statusline reflecting current state on
each conversation event is exactly the *desired* behavior; a pet that animated to
grab attention while you're idle would be the Clippy anti-pattern.

**What is genuinely NOT possible / must not be attempted:**
- No persistent custom GUI or clickable widget — the statusline is text-only,
  output-only. Interaction happens through slash commands, not clicks.
- No true background "life" while Claude Code is closed (and we don't want it).
- No blocking the user for pet logic, ever.

---

## 5. Why this shape — the evidence (condensed)

The design above is not aesthetic preference; each rule maps to findings:

- **Interruptions are the dominant acute stressor.** ~23 min to fully refocus
  after a break in flow; on-screen notifications produce *higher* measured
  physiological stress (lower HRV) than even in-person interruptions
  (Vanderbilt/ICSE'24). → **P0 rule 2 (never interrupt flow).**
- **Uncertainty is independently anxiogenic**; unbounded opaque waiting generates
  anticipatory anxiety, while visible progress/ETA relieves it even before the
  result is known (Grupe & Nitschke; Progress Principle — Amabile & Kramer, where
  *progress in meaningful work* is the single strongest positive driver of mood).
  → **P1 rule 5 (reduce uncertainty; surface progress).**
- **Guilt/neglect/mortality mechanics are the Tamagotchi failure mode** — comfort
  inverts into a stressor the instant neglect has consequences. → **P0 rule 1 (no
  decay/guilt/death).**
- **Gamification backfires** for already-engaged deep-work populations: streaks
  weaponize loss aversion; quotas/leaderboards feel like surveillance and erode
  autonomy. → **P0 rule 4 (no surveillance framing).**
- **What actually comforts:** "feeling heard" (empathetic acknowledgment) reduced
  loneliness on par with talking to a person (De Freitas et al., *JCR* 2026);
  virtual pets reduced anxiety **only when interaction was optional and
  available**, not demanded; ambient "body-doubling" presence supports calm focus
  (suggestive, not RCT-proven — treat as low-risk). A 30–60s exhale-focused
  breathing micro-moment is the highest-evidence *acute* relief (Stanford RCT). →
  **P2 rules 7–8, and the optional "breather at a wait-seam" feature.**
- **Clippy's autopsy** — overeager, interrupting, context-blind, knocking on the
  screen when idle — is the anti-pattern catalogue. → **P1 rule 6 (graceful
  retreat).**

Full citations in §8.

---

## 6. The Lararium model (concrete)

**The pet**
- A small creature rendered as emoji/Unicode in the statusline, e.g.
  `🥚` → `🐣` → `🐤` → `🐥` → `🐦` (placeholder art; real sprite set TBD).
- Has a **stage** (egg…adult), a **mood** (a small set: content, happy, curious,
  cozy, sleepy, cheering, reassuring), and a **bond** value that only ever grows.
- **Mood is a pure function of recent coding signal + a calm default** — never a
  countdown. Examples:
  - tests/build pass, task completes → *cheering* briefly, then settles to happy
  - long tool run in progress → *cozy / present* ("here with you 🫧")
  - a failure/error just happened → *reassuring* ("that one was tricky — we'll
    get it"), never disappointed
  - idle / user typing → *calm default*, no animation, no demand

**Growth (no failure path)**
- Bond and stage advance from **cumulative positive activity and time shared**
  (sessions, milestones, small wins) — a slow, forgiving curve. There is no way
  to stunt or lose growth through inattention. Which adult form it becomes is a
  gentle surprise, lightly influenced by *what kind of work you tend to do*
  (never a grade).

**Optional joys (all penalty-free)**
- `/lar.pet` — check in; get a warm one-line status.
- `/lar.feed` `/lar.play` — instant positive micro-moment + a few cosmetic points.
- `/lar.breather` — offer a ~45s exhale-focused breathing beat (opt-in,
  dismissible) at a wait-seam.
- Cosmetic shop (later) — spend points on purely-decorative food/hats. No stats,
  no advantage, no grind.

**"Needs are clear" — done the safe way**
The user's desire that *the pet's necessities be clear* is honored as **gentle,
never-decaying invitations**, not demands:
- At most, an occasional soft cue in the statusline (`🐤 ☕?`) meaning "I'd enjoy a
  snack if you feel like it" — with **no timer, no consequence, no repeat-nag**.
- The invitation never appears during detected active work, only at a seam.
- Ignoring it forever is completely fine and changes nothing about the pet's
  health (it has none to lose).

---

## 7. Architecture (feasible reference shape)

```
~/.claude/                         # user-scoped, all projects
├── settings.json                  # registers statusLine + non-blocking hooks
├── lararium/
│   ├── statusline.sh              # renders pet+mood from state (stdin JSON in)
│   ├── on-stop.sh                 # Stop hook: recompute mood from turn signal
│   ├── on-posttooluse.sh          # optional: react to test/build results
│   ├── state.json                 # bond, stage, mood, points, cosmetics
│   └── engine/                    # pure state-transition logic (unit-testable)
└── commands|skills/lararium/      # /lar.pet /lar.feed /lar.play /lar.breather
```

**Flow (all non-blocking, zero added latency):**
1. **Statusline** reads `state.json` + the stdin session blob → prints the pet +
   mood line. Runs on every conversation event; never blocks.
2. **Stop hook** (non-blocking) recomputes mood from the just-finished turn
   (did something pass? did an error occur? long run?) and writes `state.json`
   atomically.
3. **PostToolUse hook** (optional, rate-limited) nudges mood on notable results
   (tests green → a brief cheer).
4. **Slash commands** mutate state for opt-in joys and print a warm line.
5. **Notification hook** may, *only at idle seams* and sparingly, surface a gentle
   OS notice — off by default, user-enabled.

**Portability:** shell + JSON keeps it dependency-light and cross-platform-ish;
the state engine should be a small, pure, unit-tested module so behavior is
verifiable without the harness.

---

## 8. Open questions — RESOLVED (Phase 0)

These were the honesty gate. All resolved against Claude Code **v2.1.215** — full
record in **`harness-notes.md`**:
1. **`refreshInterval`** — ✅ real (min 1s). Design does *not* use it (no decay).
2. **`FileChanged` / `CwdChanged` / `PostCompact`** — ✅ all real, all non-blockable.
3. **Statusline stdin schema** — ✅ verified, rich (session id, cost, context %,
   git, model, PR, …); read fields defensively (some may be absent/null).
4. **Notification matchers** — `idle_prompt` etc. confirmed; full enum
   UNCONFIRMED. OS-notify commands are standard (macOS/Linux/Windows).
5. **State scope** — ✅ decided: **one persistent pet per user** at
   `~/.claude/lararium/state.json` (continuity/attachment).
6. **Statusline width** — readable via `$COLUMNS`/`$LINES` (v2.1.153+).

**Correction on the record:** earlier research doubted #1 and #2; both were wrong
— those features exist. The one adjustment is that `Stop` *can* block, so we
prefer non-blockable hooks + `async: true` + always-exit-0 (see §4). No P0
assumption failed, so no honest stop was required — Phase 0 proceeded to build.

Standing rule for later phases: if any P0-critical assumption ever proves false,
**stop and report honestly** rather than ship something that could block or nag.

---

## 9. Sources

**Tamagotchi mechanics:** Tamagotchi Wiki (Care, Death, Sickness, Evolution, Life
Cycle, Bonding, Gotchi Points, Uni, Poo, Health meter, Marriage); Thaao's Tamas
P1/P2 guides; TamaVault device guides; Wikipedia — Tamagotchi; Wellcome
Collection "The life and death of Tamagotchi"; americanpop "Pocket Mortality";
"Why did schools ban Tamagotchi?"; "Tamagotchi effect" (Grokipedia); "Purr-ogrammed
love: virtual pets" (ScienceDirect S1875952125000382).

**Claude Code surfaces:** official docs — Hooks guide, Statusline, MCP quickstart,
Plugins/Skills, Memory, Settings (docs.claude.com / code.claude.com). *Some
specifics flagged ⚠️VERIFY in §4/§8.*

**Developer anxiety & comfort:** Vanderbilt/ICSE'24 interruption-physiology study;
Gloria Mark / Microsoft Research on refocus cost; PLOS ONE 2022 micro-breaks
meta-analysis (Albulescu et al.); Stanford breathwork RCT (Balban/Huberman, *Cell
Reports Medicine*); Amabile & Kramer *Progress Principle* (HBS); Grupe & Nitschke
(*Nature Rev. Neuroscience*) & Frontiers in Psychiatry on Intolerance of
Uncertainty; De Freitas et al. "AI Companions Reduce Loneliness" (*JCR* 2026 /
arXiv 2407.19096); Kurume University virtual-pet study; body-doubling (Simply
Psychology, ADDA); gamification dark side (ResearchGate, SHRM, Cohorty on
streaks); Guenes et al. impostor phenomenon in SWEs (arXiv 2312.03966); "Lessons
from Clippy" (The New Stack).

**Evidence-quality note:** interruption cost, micro-breaks, breathwork, uncertainty-
anxiety, AI-companion loneliness, and impostor prevalence rest on controlled
studies / meta-analyses / large surveys (high confidence). Ambient-presence /
body-doubling comfort is plausible-mechanism + community-validated, not
RCT-proven — designed here as a *low-risk* bet.
