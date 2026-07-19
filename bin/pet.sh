#!/usr/bin/env sh
# Lararium /lar.pet check-in. Prints a warm one/two-line status; never fails loudly.
set -u

script_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"

PYTHONPATH="$script_dir/../src" python3 -m lararium.pet 2>/dev/null \
  || printf '🥚 Lar · keeping you company.\n'
