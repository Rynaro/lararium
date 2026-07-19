# Harness Notes — verified Claude Code capabilities

The honesty gate for Lararium. Every ⚠️VERIFY item from `knowledge-base.md §8`
was checked against the **official docs** and the **installed Claude Code
`v2.1.215`**. Verdicts: **CONFIRMED** / **UNCONFIRMED** / **FALSE**.

> **Honest correction:** in the initial research I was *skeptical* that a
> statusline `refreshInterval` and the `FileChanged` / `CwdChanged` /
> `PostCompact` hooks existed. **They all do.** I was wrong to doubt them, and
> I'm recording that plainly rather than quietly moving on. One finding cuts the
> other way and matters for our safety rule: **`Stop` *can* block** — so we treat
> it carefully (below).

Sources: `code.claude.com/docs/en/statusline.md`, `.../hooks.md`,
`.../settings.md` (fetched 2026-07-19).

---

## A. Statusline — the primary "always-around" surface

| # | Item | Verdict |
|---|------|---------|
| A1 | `statusLine` in settings.json: `{"type":"command","command":"…"}`; optional `padding`, `refreshInterval`, `hideVimModeIndicator` | ✅ CONFIRMED |
| A2 | Rich JSON on stdin (see schema below) | ✅ CONFIRMED |
| A3 | `refreshInterval` (timer refresh, min 1s) **exists** | ✅ CONFIRMED |
| A4 | Output-only, non-interactive, **non-blocking**, multi-line, ANSI + emoji, OSC-8 links | ✅ CONFIRMED |

**Refresh model.** Event-driven by default — re-runs after each new assistant
message, after `/compact`, on permission-mode change, on vim-mode toggle;
debounced ~300ms; an in-flight run is cancelled if superseded. `refreshInterval`
*additionally* re-runs on a fixed timer (docs: "Set this when your status line
shows time-based data … or when background subagents change git state while the
main session is idle. Leave it unset to run only on events.").

**Stdin JSON (fields we may use), confirmed present in v2.1.215:**
`session_id`, `session_name`, `version`, `transcript_path`, `cwd`,
`model.{id,display_name}`, `workspace.{current_dir,project_dir,repo.{host,owner,name}}`,
`cost.{total_cost_usd,total_duration_ms,total_lines_added,…}`,
`context_window.{used_percentage,remaining_percentage,…}`,
`exceeds_200k_tokens`, `fast_mode`, `effort.level`, `thinking.enabled`,
`rate_limits.{five_hour,seven_day}.{used_percentage,resets_at}`,
`output_style.name`, `vim.mode`, `agent.name`, `pr.{number,url,review_state}`.
Some fields may be absent/null (outside git, no PR, vim off) — read defensively.

**Rendering.** Multi-line (one row per printed line); ANSI colours (`\033[..m`);
emoji; OSC-8 hyperlinks. Terminal size via `$COLUMNS` / `$LINES` env vars
(v2.1.153+) — `tput cols` won't work (output is captured, not a TTY). Statusline
temporarily hides during autocomplete, help, and permission prompts.

**Bottom line:** ideal ambient surface — zero latency, never blocks, always
visible. *Our design does not need `refreshInterval`* (the pet has no decay to
tick), and idle self-animation would be the Clippy anti-pattern — so we leave it
unset by default and reflect state on natural events.

---

## B. Hooks — reaction surface

**All nine we planned around are real.** The full event set is much larger
(Setup, UserPromptExpansion, PermissionRequest, PermissionDenied,
PostToolUseFailure, PostToolBatch, MessageDisplay, SubagentStart, TaskCreated,
TaskCompleted, StopFailure, TeammateIdle, InstructionsLoaded, ConfigChange,
CwdChanged, FileChanged, WorktreeCreate/Remove, PostCompact, Elicitation*, …).

**Blocking semantics (the safety-critical part):**

| Can BLOCK (exit 2) — avoid for pet logic | CANNOT block — safe for pet logic |
|---|---|
| PreToolUse, UserPromptSubmit, **Stop**, PreCompact, SubagentStop, PermissionRequest, ConfigChange, PostToolBatch, Elicitation* | **PostToolUse**, **Notification**, **SessionStart**, **SessionEnd**, PostToolUseFailure, PermissionDenied, StopFailure, SubagentStart, **CwdChanged**, **FileChanged**, PostCompact, InstructionsLoaded |

- Exit codes: `0` = success (stdout JSON may carry a decision); `2` = blocking
  error on blockable events; other = non-blocking error.
- **`async: true`** — hooks run synchronously unless this flag is set; `async`
  guarantees a hook never sits on the user's critical path. **This is our belt
  *and* suspenders.**
- `additionalContext` (inject text) confirmed for PreToolUse, PostToolUse,
  UserPromptSubmit, Stop.
- Timeouts: default 600s (command); UserPromptSubmit 30s; MessageDisplay 10s.
- Notification matchers: `idle_prompt`, `permission_prompt`, `auth_success`
  exist; the **full enum is UNCONFIRMED** (docs say "etc.").

**Correction to the design:** the knowledge base originally treated `Stop` as a
safe non-blocking tick. `Stop` **can** block. Rule going forward — Lararium's
`Stop`/`PostToolUse` glue **always exits 0** and is marked **`async: true`**, and
we **prefer `PostToolUse` / `SessionStart` / `SessionEnd` / `Notification`**
(structurally non-blockable) wherever a choice exists.

---

## C. State storage

✅ CONFIRMED safe to write durable files under `~/.claude/…` (e.g.
`~/.claude/lararium/state.json`) and project `.claude/…`. No reserved-dir
caveats documented; the `/statusline` command itself scaffolds into `~/.claude/`.
**Decision:** one pet per user at `~/.claude/lararium/state.json` (continuity).

---

## D. OS notification portability

✅ Standard approach (not prescribed by Claude Code, general practice):
macOS `osascript` / `terminal-notifier`; Linux `notify-send`; Windows PowerShell
toast. To be used **only** at idle seams, off by default (Phase 4).

---

## Net effect on the plan

Nothing in the design was falsified — and the surfaces are *richer* than assumed.
The only adjustment is tightening the "never block" guarantee: **`async: true` +
always-exit-0 + prefer non-blockable hooks.** No P0 assumption failed, so we
proceed to build (no honest stop required).
