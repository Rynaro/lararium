#!/usr/bin/env sh
# Lararium statusline renderer.
#
#   * Reads the JSON Claude Code sends on stdin (once).
#   * If LARARIUM_BASE_STATUSLINE is set, it renders that existing statusline
#     first, so the pet COMPOSES with (never replaces) your current status.
#   * Then prints the pet line.
#
# It must never break the status row: any failure degrades to a calm egg, and
# it adds zero latency to your work (Claude Code runs the statusline off the
# critical path and captures its output).
set -u

script_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
src_dir="$script_dir/../src"

input="$(cat)"  # consume stdin once; share it with both renderers

if [ -n "${LARARIUM_BASE_STATUSLINE:-}" ]; then
  # Render the existing statusline, then guarantee exactly one trailing newline
  # so the pet always lands on its own line below it (command substitution
  # strips trailing newlines; printf re-adds a single one).
  base_out="$(printf '%s' "$input" | sh -c "$LARARIUM_BASE_STATUSLINE" 2>/dev/null || true)"
  [ -n "$base_out" ] && printf '%s\n' "$base_out"
fi

printf '%s' "$input" | PYTHONPATH="$src_dir" python3 -m lararium.statusline 2>/dev/null \
  || printf '🥚 Lar · keeping you company\n'
