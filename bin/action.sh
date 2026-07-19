#!/usr/bin/env sh
# Lararium optional-joy action: feed | play | pet | shop | buy <item> |
# mute | unmute. Prints a warm line; never fails loudly.
# Usage: sh action.sh <action> [arg]
set -u

script_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"

PYTHONPATH="$script_dir/../src" python3 -m lararium.action "${1:-pet}" "${2:-}" 2>/dev/null \
  || printf '🥚 Lar · keeping you company.\n'
