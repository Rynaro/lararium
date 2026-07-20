#!/usr/bin/env sh
# Lararium uninstaller -- restores your previous statusline. Keeps your pet.
#
# Best-effort: recovers a composed base statusline from the wrapped command. If
# anything looks off, restore the timestamped *.lararium-backup.* file instead.
set -eu

repo_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
claude_dir="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
settings="$claude_dir/settings.json"
wrapper="$repo_dir/bin/statusline.sh"

command -v jq >/dev/null 2>&1 || { echo "error: jq required." >&2; exit 1; }
[ -f "$settings" ] || { echo "no settings.json; nothing to do."; exit 0; }

current="$(jq -r '.statusLine.command // empty' "$settings")"
case "$current" in
  *"$wrapper"*)
    base="$(printf '%s' "$current" \
      | sed -n "s/^LARARIUM_BASE_STATUSLINE='\(.*\)' sh .*/\1/p" \
      | sed "s/'\\\\''/'/g")"
    tmp="$settings.tmp.$$"
    if [ -n "$base" ]; then
      jq --arg cmd "$base" '.statusLine={"type":"command","command":$cmd}' "$settings" > "$tmp"
      echo "restored your previous statusline: $base"
    else
      jq 'del(.statusLine)' "$settings" > "$tmp"
      echo "removed the Lararium statusline."
    fi
    mv "$tmp" "$settings" ;;
  *) echo "statusline is not Lararium's -- leaving it untouched." ;;
esac

# Remove our reaction hooks (any handler that runs bin/hook.sh), then drop
# emptied event arrays and an emptied .hooks object -- never touch your own hooks.
hookcmd="sh $repo_dir/bin/hook.sh"
if jq -e --arg c "$hookcmd" '[.. | .command? // empty] | index($c) != null' "$settings" >/dev/null 2>&1; then
  tmp="$settings.tmp.$$"
  jq --arg cmd "$hookcmd" '
    if .hooks then
      .hooks |= with_entries(.value |= map(select((.hooks // []) | any(.command == $cmd) | not)))
      | .hooks |= with_entries(select((.value | length) > 0))
      | (if (.hooks | length) == 0 then del(.hooks) else . end)
    else . end
  ' "$settings" > "$tmp"
  mv "$tmp" "$settings"
  echo "removed the reaction hooks."
fi

for c in pet feed play breather mute unmute shop buy scene; do
  f="$claude_dir/commands/lar.$c.md"
  if [ -f "$f" ] && grep -qE "bin/(pet|action)\.sh|Lar is breathing along" "$f" 2>/dev/null; then
    rm -f "$f"
    echo "removed the /lar.$c command."
  fi
done

echo "your pet stays at $claude_dir/lararium/state.json (delete it yourself to start over)."
