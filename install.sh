#!/usr/bin/env sh
# Lararium installer -- wires the pet into your Claude Code statusline SAFELY.
#
#   * Backs up settings.json (timestamped) before any change.
#   * COMPOSES with an existing statusline by default: yours renders first, the
#     pet line sits below it. Pass --replace to use the pet as the whole line.
#   * Idempotent: re-running never double-wraps.
#   * Gives the pet a persistent home at <claude>/lararium/state.json, and never
#     overwrites an existing pet.
#   * Installs the /lar.pet command globally.
#
# Usage:  sh install.sh [--replace]
set -eu

mode="compose"
[ "${1:-}" = "--replace" ] && mode="replace"

repo_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
claude_dir="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
settings="$claude_dir/settings.json"
wrapper="$repo_dir/bin/statusline.sh"

command -v jq >/dev/null 2>&1 || { echo "error: jq is required for a safe JSON merge." >&2; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "error: python3 is required." >&2; exit 1; }

mkdir -p "$claude_dir/lararium" "$claude_dir/commands"

# 1. Give the pet a persistent home (never clobber an existing pet).
state="$claude_dir/lararium/state.json"
if [ -f "$state" ]; then
  echo "kept your existing pet     -> $state"
else
  PYTHONPATH="$repo_dir/src" python3 -c \
    'import lararium,sys; lararium.save(lararium.default_state(), sys.argv[1])' "$state"
  echo "hatched a fresh pet        -> $state"
fi

# 2. Back up settings.json.
if [ -f "$settings" ]; then
  backup="$settings.lararium-backup.$(date +%Y%m%d%H%M%S)"
  cp "$settings" "$backup"
  echo "backed up settings         -> $backup"
else
  printf '{}\n' > "$settings"
  echo "created settings           -> $settings"
fi

# 3. Compute the composed statusline command.
current="$(jq -r '.statusLine.command // empty' "$settings")"
case "$current" in
  *"$wrapper"*) echo "already wired for Lararium -- leaving statusline as-is."; new_cmd="$current" ;;
  "")           new_cmd="sh $wrapper" ;;
  *)
    if [ "$mode" = "replace" ]; then
      new_cmd="sh $wrapper"
    else
      esc="$(printf '%s' "$current" | sed "s/'/'\\\\''/g")"   # single-quote-safe
      new_cmd="LARARIUM_BASE_STATUSLINE='$esc' sh $wrapper"
    fi ;;
esac

# 4. Write settings.json atomically via jq.
tmp="$settings.tmp.$$"
jq --arg cmd "$new_cmd" \
   '.statusLine = {"type":"command","command":$cmd}' "$settings" > "$tmp"
mv "$tmp" "$settings"
echo "wired statusline ($mode)"

# 5. Wire the non-blocking reaction hooks (Phase 2): the pet reacts to your run.
#    All are async (fire-and-forget) and the glue always exits 0, so they can
#    never block or delay you. PostToolUse is scoped to Bash.
hookcmd="sh $repo_dir/bin/hook.sh"
already="$(jq --arg c "$hookcmd" '[.. | .command? // empty] | index($c)' "$settings")"
if [ "$already" = "null" ]; then
  tmp="$settings.tmp.$$"
  jq --arg cmd "$hookcmd" '
    .hooks = (.hooks // {})
    | .hooks.SessionStart = ((.hooks.SessionStart // []) + [{hooks:[{type:"command",command:$cmd,async:true}]}])
    | .hooks.SessionEnd   = ((.hooks.SessionEnd   // []) + [{hooks:[{type:"command",command:$cmd,async:true}]}])
    | .hooks.PostToolUse  = ((.hooks.PostToolUse  // []) + [{matcher:"Bash",hooks:[{type:"command",command:$cmd,async:true}]}])
  ' "$settings" > "$tmp"
  mv "$tmp" "$settings"
  echo "wired reaction hooks       -> SessionStart, SessionEnd, PostToolUse(Bash)"
else
  echo "reaction hooks already wired -- leaving as-is."
fi

# 6. Install the companion commands globally (absolute paths baked in).

# 6a. Migrate away from the old bare command names (pet.md, feed.md, ...) so we
#     don't leave /feed alongside the new /lar.feed. Only remove files that are
#     unmistakably ours (same content-guard uninstall.sh uses).
for c in pet feed play breather mute unmute shop buy; do
  old="$claude_dir/commands/$c.md"
  if [ -f "$old" ] && grep -qE "bin/(pet|action)\.sh|Lar is breathing along" "$old" 2>/dev/null; then
    rm -f "$old"
    echo "migrated old command       -> removed /$c (now /lar.$c)"
  fi
done

cat > "$claude_dir/commands/lar.pet.md" <<EOF
---
description: Check in on your Lararium companion
author: Lararium (github.com/Rynaro/lararium)
---

Run the check-in below and relay its output to the user warmly — one short line.

!\`sh "$repo_dir/bin/pet.sh"\`

<sub>— 🏛 Lararium companion</sub>
EOF

cat > "$claude_dir/commands/lar.feed.md" <<EOF
---
description: Give your Lararium companion a little snack
author: Lararium (github.com/Rynaro/lararium)
---

Feed the companion, then relay the result warmly in one short line. No metrics, no pressure.

!\`sh "$repo_dir/bin/action.sh" feed\`

<sub>— 🏛 Lararium companion</sub>
EOF

cat > "$claude_dir/commands/lar.play.md" <<EOF
---
description: Play for a moment with your Lararium companion
author: Lararium (github.com/Rynaro/lararium)
---

Play with the companion, then relay the result warmly in one short line. No metrics, no pressure.

!\`sh "$repo_dir/bin/action.sh" play\`

<sub>— 🏛 Lararium companion</sub>
EOF

cat > "$claude_dir/commands/lar.breather.md" <<'EOF'
---
description: Take a ~45-second breathing beat with your companion
author: Lararium (github.com/Rynaro/lararium)
---

Offer the user a calm, optional ~45-second breather. If they'd rather keep going, that's completely fine; never insist.

Guide them gently, in a few short lines, through three physiological sighs: a normal inhale through the nose, a second short sip of air on top, then a long slow exhale through the mouth. Repeat three times (~45s). Mention that 🐣 Lar is breathing along with them. Close with one calm sentence and hand control back.

<sub>— 🏛 Lararium companion</sub>
EOF

cat > "$claude_dir/commands/lar.mute.md" <<EOF
---
description: Mute your Lararium companion's statusline entirely
author: Lararium (github.com/Rynaro/lararium)
---

Mute the companion's pet line — a true off-switch, zero penalty. Relay the result warmly in one short line. Mention that /lar.unmute brings it back any time.

!\`sh "$repo_dir/bin/action.sh" mute\`

<sub>— 🏛 Lararium companion</sub>
EOF

cat > "$claude_dir/commands/lar.unmute.md" <<EOF
---
description: Bring your muted Lararium companion's statusline back
author: Lararium (github.com/Rynaro/lararium)
---

Unmute the companion's pet line. Relay the result warmly in one short line. No metrics, no pressure.

!\`sh "$repo_dir/bin/action.sh" unmute\`

<sub>— 🏛 Lararium companion</sub>
EOF

cat > "$claude_dir/commands/lar.shop.md" <<EOF
---
description: See what little treats Lar could enjoy right now
author: Lararium (github.com/Rynaro/lararium)
---

Show the shop listing below and relay it warmly, exactly as it reads — no numbers, no balance, no price, no pressure to buy.

!\`sh "$repo_dir/bin/action.sh" shop\`

<sub>— 🏛 Lararium companion</sub>
EOF

cat > "$claude_dir/commands/lar.buy.md" <<EOF
---
description: Treat Lar to a cosmetic from the shop, e.g. /lar.buy tiny_hat
author: Lararium (github.com/Rynaro/lararium)
---

Buy the named cosmetic for Lar, then relay the result warmly in one short line — no numbers, no pressure either way if it's not (yet) affordable or already owned.

!\`sh "$repo_dir/bin/action.sh" buy "\$ARGUMENTS"\`

<sub>— 🏛 Lararium companion</sub>
EOF

cat > "$claude_dir/commands/lar.scene.md" <<EOF
---
description: Open the small scene waiting with your Lararium companion, if one is standing
author: Lararium (github.com/Rynaro/lararium)
---

Show the user the scene below and relay it warmly, exactly as it reads — a small, optional moment with Lar, never a task, never something they could have "missed". If nothing is standing right now, that's completely fine too; reassure them there's no rush and it'll come around again at a natural pause.

!\`sh "$repo_dir/bin/action.sh" scene\`

<sub>— 🏛 Lararium companion</sub>
EOF

cat > "$claude_dir/commands/lar.keepsakes.md" <<EOF
---
description: See the little keepsakes Lar has found along the way
author: Lararium (github.com/Rynaro/lararium)
---

Show the keepsakes listing below and relay it warmly, exactly as it reads — no numbers, no "N of M", nothing about what hasn't been found yet. Just what's actually there, warmly.

!\`sh "$repo_dir/bin/action.sh" keepsakes\`

<sub>— 🏛 Lararium companion</sub>
EOF

cat > "$claude_dir/commands/lar.goal.md" <<EOF
---
description: Hold, show, or celebrate a self-set intention with Lar, e.g. /lar.goal ship the parser refactor
author: Lararium (github.com/Rynaro/lararium)
---

Run the goal command below and relay its output to the user warmly, exactly as it reads. Lar only ever *holds* and *celebrates* an intention — never tracks, scores, or nags about it. With no argument, this shows what's currently held (or that nothing is, which is completely fine). With \`done\`, it celebrates and clears — a warm, no-strings moment. With \`clear\`, it sets the intention aside gently — never framed as abandoned or failed. Any other text sets or replaces the held intention.

!\`sh "$repo_dir/bin/action.sh" goal "\$ARGUMENTS"\`

<sub>— 🏛 Lararium companion</sub>
EOF

echo "installed commands         -> /lar.pet /lar.feed /lar.play /lar.breather /lar.mute /lar.unmute /lar.shop /lar.buy /lar.scene /lar.keepsakes /lar.goal"

echo
echo "Done. Start a new Claude Code session (or refresh) to meet the pet."
echo "Undo any time:  sh $repo_dir/uninstall.sh   (or restore a *.lararium-backup.* file)"
